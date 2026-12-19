# Weekly review, Sat Dec 19, 2026

Week covered: Mon Dec 14 - Fri Dec 18 (scoreboard: everything since Dec 4). Sources: Alpaca paper account (orders with
first-try limits, fills, fee activities, positions: none open), `ledger/trades.csv`, `runs/`, the auditor's daily
closing-quote marks in `notes/AUDIT_LOG.md`, GitHub Actions run list (998 runs Dec 13-19), the week's `results/` files.
New checks: `python -m lab.weekly_dec19` -> `results/2026-12-19-weekly-options.csv`, `-weekly-c2-330-trades.csv`,
`-weekly-c2-overlap.csv`, `-weekly-cw-priced.csv`, `-weekly-cw-volume.csv`; scoreboard in `-weekly-scoreboard.csv`.
New option bars: `data/options/weekly_1219_put_bars30.csv` (3,558 thirty-minute bars, 154 C2 contracts, trade days only;
21,687 fetched) and `data/options/weekly_1219_put_bars.csv` (150 daily bars, 11 neighbor strikes).
Data refreshed: XLK/XLV/XLI daily (Dec 14-18 appended; closes = the auditor's), SPY 1h (Dec 14-18 appended, 35 bars),
SPY 15m replaced (Sep 25 - Dec 18, 60 days, 1,549 bars). SPY/QQQ/IWM/DIA daily were already current (Alpaca refresh,
SPY/DIA Dec 18 dividend applied). VIX was current: the hand-added Dec 14-18 closes equal Yahoo's to the cent.
Old rows were not rewritten (text-only appends).

## 1. Scoreboard since Dec 4 (paper)

Too few trades to judge anything: 22 closed trades in total; no strategy is near 30. The account is flat (no open
positions), so every number is final for now. P/L after Alpaca's pass-through fees ($5.82 since Dec 4, split by the
day's fills; $0.22 of it was the Dec 4 setup test).

| | B Loose | C Big | C2 Big 2 | CW Big Wide | D Wild | E Research | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bankroll | $5,000 | $5,000 | $5,000 | $10,000 | $5,000 | $5,000 | $35,000 |
| Closed trades | 4 | 0 | 0 | 0 | 17 | 1 | 22 |
| Win rate | 0% | - | - | - | 41% | 0% | 32% |
| Total P/L (after fees) | -$227.87 | $0 | $0 | $0 | -$211.84 | -$111.30 | -$551.01 |
| % of bankroll | -4.56% | 0% | 0% | 0% | -4.24% | -2.23% | -1.57% |
| Avg win / avg loss | - / -$56.75 | - | - | - | +$54.76 / -$59.07 | - / -$111.00 | +$54.76 / -$61.91 |
| Cost per round trip vs first mid | $40.00 (4) | - | - | - | $5.00 (3 dip spreads) | $83 (1) | $32.25 (8 spreads) |
| Profit factor | 0.00 | - | - | - | 0.65 | 0.00 | 0.41 |
| Worst drawdown (daily closing marks) | -$227 (-4.5%) | $0 | $0 | $0 | -$522 (-10.4%, Dec 15) | -$260 (from +$149 on Dec 15) | -$600 (-1.7%, Dec 15) |
| Open risk | $0 | $0 | $0 | $0 | $0 | $0 | $0 |
| Virtual account value | $4,772.13 | $5,000.00 | $5,000.00 | $10,000.00 | $4,788.16 | $4,888.70 | $34,448.99 |

A Small (retired Dec 5): no trades, not shown. Test-tagged rows ignored.
Cross-check: Alpaca cash $99,426.77 = $100,000 + ledger P/L (-$567.41, incl. the -$22 test) - $5.82 fees (exact).
Ledger = Alpaca: all 23 rows' order ids exist and are filled; no filled strategy order is missing from the ledger.
This week alone: B -$92 (2 closed), D +$126.87 closed, E -$111; on marks the total moved +$0.13 vs last Saturday.
Worst drawdowns use the auditor's closing quote mids for open trades (E's Dec 14 mid of 5.67 was flagged as inflated,
so E's peak is taken from Dec 15, mid 5.00). Dec 15 was the low point: D's IWM spread and IBS shares were under water.

D Wild by part:

| Part | Trades | Wins | P/L | Avg trade | PF | Backtest expectation | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dip spreads (wdip) | 3 | 0 | -$217.00 | -$72.33 | 0.00 | PF 1.09 real / 0.88 doubled: expected to lose | learning (<15) |
| SPY breakout (wbo) | 10 | 5 | +$65.12 | +$6.51 | 1.24 | PF 1.06 unseen at doubled cost (rejected Dec 5) | learning (<15) |
| IBS shares (wibs) | 4 | 2 | -$55.53 | -$13.88 | 0.46 | PF ~1.45 at doubled cost deciding 35 min early | learning (<15) |

D's fees are $4.43 (mostly the breakout's share sales), so its account is $4,788.16 (runs/wild_scoreboard.md shows
$4,792.59 before fees). Floor $4,000 is $788 away. No part has 15 trades, so nothing can be benched.

### Why C, C2 and CW made no trades (2 weeks)
They only buy dips while the price is ABOVE its 200-day average. All of Dec 14-18 SPY, QQQ, IWM, DIA, XLK and XLI were
under it (SPY 727.39 vs 731.55 on Friday, 0.6% under); only XLV was above, and it was inside its Dec 10 rule trade
until Dec 17 (that entry never filled). Rules working as designed. C2 signals vs fills since Dec 7: 1 / 0 (XLV).
A SPY close over its 200-day with RSI(2) under 10 would be the first C/CW signal.

### Fill cost vs mid (BACKLOG #14)

New this week:

| Order | First-try mid | Filled | Cost vs mid |
| --- | --- | --- | --- |
| B QQQ close Dec 15 | 1.07 debit | 1.21 | $14 |
| B SPY close Dec 15 (4 tries, exit retries) | 1.35 | 1.75 | $40 |
| D IWM close Dec 16 | 1.24 | 1.24 | $0 |
| E QQQ close Dec 18 (6 tries, sold a debit spread) | 2.90 credit | 2.40 | $50 |

Since Dec 4: 16 spread fills cost $258 vs the first-try mid. The 8 closed round trips: B $27, $71, $48, $14
(avg $40); D dip $23, -$14, $6 (avg $5); E $83. All 8 average $32.25; the 7 B/D credit spreads $25. In backtest terms
that is the "paper" cost level ($24 a round trip, $0.12 a leg), 2x the "doubled" level used for the pass bar.
At paper-level costs the backtests say: C PF 1.16, CW 2.23-2.54, C2 (live timing, below) 0.92, B 0.70, D dip 0.55.

### Backtest expectations vs live

| | Backtest (real option prices) | Live so far |
| --- | --- | --- |
| B Loose | 45 trades/yr, 60% wins, avg win +$55 / loss -$61, PF 1.35 real, 1.09 doubled | 4 closed, 0 wins (0.4^4 = 2.6% chance at a 60% win rate), avg loss -$56.75 |
| C Big | 29/yr, 84% wins, PF 2.39 real, 1.93 doubled | 0 (no signals: under the 200-day) |
| C2 | 28/yr, PF 1.88 real, 2.33 with TP 50% | 0 (1 signal, unfilled); TP never ran live |
| CW | ~29/yr, PF 3.28 doubled with the 6 missing puts modeled (below) | 0 (no signals) |
| D dip | PF 1.09 real, 0.88 doubled | 3 closed, 0 wins |
| D breakout | PF 1.06 unseen at doubled cost | 10, 5 wins, PF 1.24 |
| D IBS | ~31 trades/yr/ticker, PF ~1.45 doubled (deciding 35 min early) | 4 closed, 2 wins, PF 0.46 |
| E | no backtest possible (judgment) | 1 closed, -$111 (closed early by the research; saved ~$50-75 vs holding) |

## 2. Robustness review

Versions evaluated in this review: C2 at 3:30 PM 1 rule x 2 exits x 4 costs (+ periods, tickers); C2/C/CW overlap 5
sets; CW 2 pricing variants x 4 costs (+ periods). About 150 numbers looked at, all in the CSVs. Nothing was tuned.

### a. C2 re-check (C asked)

New check 1: **priced ~30 minutes before the close.** The live trader acts ~3:20-3:40 PM ET, but the Dec 5 test priced
everything at the daily close. Here C2's same 77 contracts are priced at the last trade at or before 3:30 PM ET
(Alpaca 30-minute bars) on entry, take-profit and exit days. 75 priced (1 had no trade by 3:30 on entry day, 1 broke
the $450 cap at 3:30). Signals still use the close.

| C2 (DIA, XLK, XLV, XLI), same 75 trades | real ($6/rt) | doubled ($12) | $0.09 ($18) | paper ($24) |
| --- | --- | --- | --- | --- |
| At the close, rule exit | 1.87 | 1.49 | 1.17 | 0.90 |
| At the close, TP 50% | 2.21 | 1.76 | 1.39 | 1.06 |
| At 3:30 PM, rule exit | 1.56 | 1.24 | 0.97 | 0.74 |
| **At 3:30 PM, TP 50% (the live rule)** | **1.87** | **1.50** | **1.19** | **0.92** |
| ... 2024-25 (47 trades) | 2.09 | 1.74 | 1.42 | 1.12 |
| ... 2026 (28 trades) | 1.48 | 1.14 | 0.87 | 0.67 |

By ticker at 3:30 with TP, doubled cost: DIA 1.26 (26 trades), XLK 1.18 (23), XLV 2.26 (14), XLI 4.20 (12). Pricing
30 minutes early costs about $3 a trade (avg +$13.3 -> +$10.2 at doubled cost; exit debits average $0.03 higher).

New check 2: **overlap with C** (same days, combined drawdown), doubled cost, C2 with TP:

| | Total | Worst drawdown | Worst month |
| --- | --- | --- | --- |
| C alone ($5) | +$1,209 | -$810 | -$629 (Mar 2025) |
| C2 alone | +$1,126 | -$312 | -$278 (Mar 2025) |
| C + C2 | +$2,335 | -$1,076 | -$907 (Mar 2025) |
| CW alone ($10, priced below) | +$3,713 | -$996 | -$880 (Mar 2025) |
| C + CW + C2 (the live lineup, $20,000) | +$6,048 | -$1,953 | -$1,787 (Mar 2025) |

49 of C2's 77 trades started on a day C also entered; same-day P/L correlation 0.42. C2's losers are split 8 on
C days (C lost too on 4 of them) and 10 on other days, so it diversifies a little, but all three lose together in a
selloff month: the live lineup's worst month is about -9% of its $20,000.

3. TP closes this week vs the backtest: none. C2 held no spread, so the take-profit has still never run live.

**Verdict: keep on watch (C decides).** With the live timing C2 still clears the lab's bar at doubled cost (PF 1.50;
2026 1.14), so this is not a fail. But the margin is thin: at $18 a round trip it is 1.19 (2026 0.87), and at the cost
the lab's live spreads have really paid so far (~$25-32 a round trip vs mid, on more liquid SPY/QQQ/IWM options) it
loses (0.92). Its two busiest tickers (DIA, XLK) are barely over costs; the two best (XLV, XLI) have the thinnest
options, and its one live signal did not fill. Retire test unchanged: retire if most of its first ~10 signals go
unfilled or its fills cost more than ~$18 a round trip vs mid. Expect it to trip if C2 fills like the other spreads.

### b. CW re-check

Last week's review already ran the neighbors with real option prices on C's 81 trades: $7 and $8 wide ($7.50 is not a
listed width; strikes are $1 apart), 0.30 vs 0.40-delta short (results/2026-12-12-weekly-review.md): all PF 2.3-2.8 at
doubled cost with the cautious fill-in, 1.19-2.29 with the harsh one. The open question was the 6 trades whose deeper
put had no price, because the harsh vs cautious guess moved CW's PF from 1.27 to 2.52.

New check: **price those 6 trades.** First try: the listed strikes $1 above and below the missing put. They had no
trade on the entry day either (those deep strikes simply did not trade that day). So the missing put is priced with
Black-Scholes using that day's skew: implied vols backed out of the short put and C's $5-lower put (both traded), the
skew extended in a straight line to $10 lower. Exits use the real print where one exists; a second version also models
the exit (one real exit print, QQQ Mar 5 2025, sat far from the other legs).

| CW $10 wide, C's 81 trades | real | doubled | $0.09 | paper | Worst DD (doubled) | doubled 2024-25 / 2026 |
| --- | --- | --- | --- | --- | --- | --- |
| Last week, cautious fill-in | 2.83 | 2.52 | 2.21 | - | -$1,417 | 1.69 / 8.17 |
| Last week, harsh fill-in | - | 1.27 | - | - | -$1,787 | 1.01 / 1.99 |
| **6 entries modeled, real exits** | **3.67** | **3.28** | **2.90** | **2.54** | -$996 | 2.30 / 8.27 |
| 6 entries and exits modeled | 3.17 | 2.84 | - | 2.23 | -$1,247 | 1.95 / 8.27 |
| C ($5), same 81 trades | 2.39 | 1.93 | 1.52 | 1.16 | -$810 | 1.52 / 3.84 |

On the 6 trades alone CW loses -$742 to -$980 (doubled) where C lost -$583: two of them (IWM and QQQ, Feb 21 2025)
were big losers. The harsh guess (every missing C loser loses CW's full risk) was too harsh; the cautious guess was
about right. CW also holds up best at live-level costs (2.23-2.54 at $24 a round trip vs C 1.16), because a wider
spread collects more credit for the same per-contract cost.

How thin is the deeper put? Daily volume on C's 81 entry days:

| Leg | Median contracts | Days under 10 contracts | Days with no trade |
| --- | --- | --- | --- |
| Short put (C and CW) | 791 | 0% | 0% |
| Long put $5 lower (C) | 600 | 1% | 0% |
| Long put $10 lower (CW) | 235 | 12% | 7% |

Live fills vs C's: none to compare. CW and C have made no trades yet (no signals under the 200-day).

**Verdict: keep.** CW passes with real prices on 75 trades and a model on 6, both periods (2024-25 1.95-2.30 at
doubled cost), all neighbors, and live-level costs. The cost is a bigger drawdown (-$1,000 to -$1,250 on $10,000).
Watch item stays: the deeper put trades thinly (no trade on 7% of entry days), so watch CW's first fills; when the
$10-lower strike is missing, the trader moves to the next expiration (Dec 7 fix) or skips.

### c. D's IBS part

- Live: 4 entries, 4 exits, 2 wins, -$55.53 (PF 0.46): Dec 7 QQQ/IWM held 5 days into a falling market (-$102.58),
  Dec 15 QQQ/IWM sold the next day at IBS > 0.8 (+$47.05). Backtest: ~31 trades a year per ticker, PF 1.5-1.7 at doubled
  cost at the close, ~1.45 deciding 35 minutes early. With 2 open at most and up to 5-day holds the live pace (~2
  entries a week) is about what the cap allows. 4 trades say nothing yet (needs 15+).
- SPY skipped because the breakout was active: 8 of 10 trading days (Dec 7, 9, 10, 11, 14, 15, 17, 18). SPY closed with
  IBS under 0.2 on 3 of them (Dec 10, 14, 15). Dec 10 the 2-open cap was full anyway; Dec 14 the cap was free (cost: one
  SPY entry, about break-even by Dec 16's exit); Dec 15 SPY would have replaced one of the two buys. Cost so far: about
  one entry.
- Run-time vs close flips (decides ~35 min early): 3 so far (Dec 7 entry, Dec 9 and Dec 16 exits), going both ways.

### d. This week's research: pass/weak ideas re-checked

None to re-check: all five ideas tested this week FAILED, and the auditor reproduced each one the next day.

| # | Idea | Researcher (results file) | Weekly review |
| --- | --- | --- | --- |
| 25 | Thin-strike guard (nearest strike within $1-3) | FAIL: 6 versions lose on the trades they add, 2024-25 PF 0.61-0.82 (2026-12-14) | no re-check needed |
| 22 | Different spread shape for E | FAIL: 0 of 4 checks beat the live shape (2026-12-15) | no re-check needed |
| 12 | Micro futures for C's prop account | FAIL for the prop account: no better than luck in the evaluation replay (2026-12-16) | no re-check needed |
| 9 | Opening range breakout + VWAP/volume | FAIL: 0 of 24 versions profitable on 2016-21, pick unseen 0.99 (2026-12-17) | no re-check needed |
| 13 | D's dip on fewer tickers | FAIL: QQQ-only unseen 1.63 but 3 of 8 nearby settings (2026-12-18) | no re-check needed |

Backlog re-ordered: the list had no testable idea left. Added #26 (C and CW priced ~30 min before the close: the C2
check above showed timing costs ~$3 a trade), #27 (what to trade while the market is under its 200-day: C, C2, CW have
been idle for two weeks), #28 (B/D dips only above the 200-day). #18 patient orders still waits on C, and matters more
now that live round trips cost ~$32 vs mid.

### e. B probation (retire if its first 10 closed trades cost more than ~$14 per spread vs mid, or PF < 1)

| | Closed trades | Cost per round trip vs mid | PF | Status |
| --- | --- | --- | --- | --- |
| B Loose | 4 of 10 | $40 ($27, $71, $48, $14) | 0.00 (0 wins, -$227) | **cost test can no longer be passed** |

B has already spent $160 vs mid on 4 round trips. To average $14 over 10 trades it may spend $140 in total, so even if
its next 6 round trips filled exactly at mid ($0 each) the average would be $16. Only fills BETTER than mid would save
it (2 of 16 lab fills so far, by $15 and $2). The PF test is still open, but it needs 5-6 wins in the next 6 trades
to reach 1.0.

## 3. Outside clock (cron-job.org -> clock.yml)

| Day | Clock ticks (of 132) | Morning numbers | E executor | D Wild checks (of 36) | Trader (acting run) | Refresh |
| --- | --- | --- | --- | --- | --- | --- |
| Mon Dec 14 | 132 | 13:20 UTC | 4 (14:10, 15:10, 19:10, 20:10) | 36 | 20:20 | 22:05 |
| Tue Dec 15 | 132 | 13:20 | 4 | 36 | 20:20 | 22:05 |
| Wed Dec 16 | 132 | 13:20 | 4 | 36 | 20:20 | 22:05 |
| Thu Dec 17 | 132 | 13:20 | 4 | 36 (18:15 started by GitHub's own timer; the clock skipped it correctly) | 20:20 | 22:05 |
| Fri Dec 18 | 132 (2 failed: 20:00, 20:05, GitHub network blip) | 13:20 | 4 | 35 (20:00 missed, no effect; 18:00 started by GitHub's timer) | 20:20 | 22:05 (ran 01:04 UTC Sat via GitHub's timer too) |

No missed day. 179 of 180 D Wild checks ran; every other job ran on time every weekday; each day has its
runs/<date>-trader.md. Claude tasks: auditor and evening research ran every weekday (journal entries Dec 14-18); the
12:38 PM backup close check ran daily (Dec 18: 51 seconds, nothing due). GitHub's own timer still adds ~70 late runs
a week (harmless). Timer test (temporary) still fires (21 runs this week) and the 3 Dec 7 clock runs still show "queued".

## 4. Audit items

| Item | Status |
| --- | --- |
| IBS cap counted shares just sold (Dec 14, medium) | Fixed Dec 14; Dec 16 sells were followed by no buy signal, so not exercised live yet |
| Leg clash between strategies (Dec 11, medium) | Fixed; no clash since |
| Script gave up on an exit (Dec 9, medium) | Fixed; the exit retries worked live (B SPY Dec 15, filled on the 3rd extra try) |
| `lab.rsi2 state` dividend bug (Dec 15) / morning numbers dividend close (Dec 15) / late morning runs (Dec 16) | Fixed |
| VIX can't refresh from GitHub (Dec 8, Dec 18) | Open: hand top-ups (checked: equal to Yahoo) |
| optreal doesn't cap exit debit at the width (Dec 18, research only) | Open; this review's CW pricing caps it |
| Take-profit on an inflated mid (Dec 14: E, same trigger in C2) | Open, proposal waiting on C (price floor) |
| IBS decides 35 min early (Dec 7, 9, 16); exit-day re-entry (Dec 14) | Open (known; rule questions for C, small) |
| Thin/holiday strikes: C2 XLV (Dec 10), D DIA (Dec 7, 11) | Open (rules). Next week: Dec 24 and Dec 31 expirations list scattered strikes |
| 12:38 backup ran ~1 minute (Dec 17) | Open: still untested on a B/C signal day |
| D Wild 3 PM slot missed (Dec 18) | Open (watch): first miss since Dec 7 |
| E can't buy 5 of its 10 names (Dec 11) | Open (#22 failed; E plans only names that fit) |
| Housekeeping: timer-test.yml, research-*.yml (5 manual jobs, one re-ran on push Dec 17), 3 stuck queued runs | Open, C's call |

## 5. Proposals for C (C decides in chat; nothing was changed)
1. **Retire B Loose now.** Its own probation test can no longer be passed: 4 round trips cost $160 vs mid, so the
   10-trade average can't get under $14 even at perfect fills; 0 wins in 4 (2.6% chance at its 60% backtest win rate).
   It frees $5,000 of virtual bankroll. (Option: let it finish 10 trades for data, knowing it fails.)
2. **Keep CW as it is; keep C2 on watch** with the same retire test. CW is the strongest live idea once costs are
   real (PF 2.2-2.5 at live-level costs). C2 only clears the bar at the cost level the lab has not seen live.
   C, CW and C2 are one bet on the same dip days: their combined worst month in the backtest was -$1,787 on $20,000.
3. **Next research: costs and timing first.** Evening research tests #26 (C and CW priced ~30 min before the close,
   as done for C2 here) and #27 (a downtrend mode, shares, for the weeks the 200-day filter keeps C idle). And #18
   patient orders: with live round trips at ~$32 vs mid, better fills are worth more than any new signal. Needs C's OK.

## 6. Backlog changes
#14 updated (16 fills, $258; 8 round trips avg $32.25); #15 C2 Dec 19 line (3:30 PM pricing, overlap: keep on watch);
#16 CW Dec 19 line (6 missing puts priced: keep); #1 round 2 done for C2; new #26 (priority 1), #27 (priority 1),
#28 (priority 2); #18 stays priority 1 (waits on C).

Paper trading only. Not financial advice.
