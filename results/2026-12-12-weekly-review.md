# Weekly review, Sat Dec 12, 2026

Week covered: Fri Dec 4 - Fri Dec 11 (first full week of the scripts and the outside clock). Sources: Alpaca paper
account (orders with first-try limits, fills, fee activities, positions, closing option quotes 4:14:59 PM ET Dec 11),
`ledger/trades.csv`, `runs/`, GitHub Actions run list, the week's `results/` files.
New checks: `python -m lab.weekly_dec12` -> `results/2026-12-12-weekly-options.csv`, `-weekly-cw-neighbors.csv`,
`-weekly-overnight-sectors.csv`, `-weekly-c2-new-etf-trades.csv`; option bars in `data/options/weekly_1212_put_bars.csv`.
Data refreshed: XLK/XLV/XLI daily (Dec 7-11 added), SPY 1h (Dec 7-11 added), SPY 15m replaced (Sep 18 - Dec 11, 60 days);
SPY/QQQ/IWM/DIA/VIX daily were already current. New: data/c2/ XLY, XLP, XLU, XLB, XLC daily (2016-2026, Yahoo).

## 1. Scoreboard since Dec 4 (paper)

Too few trades to judge anything: 9 closed trades in total (the lab needs 30 per strategy).
Open positions valued at Friday's closing quote mids (shares at the close). Fees allocated per strategy from Alpaca's
fee activities ($3.45 total since Dec 4, of which $0.22 was the Dec 4 setup test).

| | B Loose | C Big | C2 Big 2 | CW Big Wide | D Wild | E Research | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bankroll | $5,000 | $5,000 | $5,000 | $10,000 | $5,000 | $5,000 | $35,000 |
| Closed trades | 2 | 0 | 0 | 0 | 7 | 0 | 9 |
| Win rate | 0% | - | - | - | 14% | - | 11% |
| Closed P/L | -$135.00 | $0 | $0 | $0 | -$334.28 | $0 | -$469.28 |
| Total P/L (incl. open, after fees) | -$119.69 | $0 | $0 | $0 | -$414.76 | -$16.68 | -$551.14 |
| % of bankroll | -2.39% | 0% | 0% | 0% | -8.30% | -0.33% | -1.57% |
| Avg win / avg loss | - / -$67.50 | - | - | - | +$113.86 / -$74.69 | - | +$113.86 / -$72.89 |
| Cost per round trip vs first mid | $49.00 (2) | - | - | - | $4.50 (2 dip spreads) | entry $33 (open) | $26.75 (4 spreads) |
| Profit factor | 0.00 | - | - | - | 0.25 | - | 0.20 |
| Worst drawdown (daily marks) | -$135 (-2.7%) | $0 | $0 | $0 | -$429 (-8.6%) | -$85 (-1.7%) | -$551 (-1.6%) |
| Open risk | $796 (2 spreads) | $0 | $0 | $0 | $405 spread + $4,291 shares | $351 | $1,552 + D shares |
| Virtual account value | $4,880.31 | $5,000.00 | $5,000.00 | $10,000.00 | $4,585.24 | $4,983.32 | $34,448.86 |

A Small (retired Dec 5): no trades, not shown. Test-tagged rows ignored.
Cross-check: Alpaca cash $95,085.18 = $100,000 + every fill since Dec 4 - $3.45 fees (exact). Account value at quote
mids $99,426.64 = $100,000 - $551.14 (strategies) - $22.22 (Dec 4 setup test). Alpaca's own equity ($99,316.14) uses stale
last-trade marks for options (AUDIT_LOG Dec 9), so it is off by ~$110.

D Wild by part:

| Part | Trades | Wins | P/L | Avg trade | PF | Backtest expectation | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dip spreads (wdip) | 2 closed + IWM open (-$1) | 0 | -$188 | -$94 | 0.00 | PF 1.09 real / 0.88 doubled: expected to lose | learning (<15) |
| SPY breakout (wbo) | 5 | 1 | -$146.28 | -$29.26 | 0.44 | PF 1.06 unseen at doubled cost: rejected Dec 5 | learning (<15) |
| IBS shares (wibs) | 0 closed, 2 open (-$77.13) | - | - | - | - | PF ~1.45 at doubled cost deciding 30 min early | learning (<15) |

D is at $4,585 (-8.3%); its floor ($4,000) is $585 away. Every part is under 15 trades, so no part can be benched yet.

Open positions at Friday's close:

| Strategy | Position | Entry | Mid now | P/L at mid | Exit plan |
| --- | --- | --- | --- | --- | --- |
| B | SPY Dec 23 685/680 put spread | 0.92 credit | 0.965 | -$4.50 | rule exit Tue Dec 15 |
| B | QQQ Dec 24 613/608 put spread | 1.12 credit | 0.915 | +$20.50 | rule exit Tue Dec 15 |
| D dip | IWM Dec 24 257/252 put spread | 0.95 credit | 0.96 | -$1.00 | rule exit (3 days) Wed Dec 16 |
| D IBS | 3 QQQ @ 642.73 | $1,928 | 640.57 | -$6.48 | 5-day limit Mon Dec 14 unless IBS > 0.8 |
| D IBS | 9 IWM @ 271.10 | $2,440 | 263.25 | -$70.65 | 5-day limit Mon Dec 14 unless IBS > 0.8 |
| E | QQQ Jan 22 2027 669/663 put debit | 3.51 debit | 3.345 | -$16.50 | +50% (5.27) / -50% (1.76) / 10 days left / QQQ > 677 |

### Why C, C2 and CW made no trades
They only buy dips while the price is ABOVE its 200-day average (a rising market). At Friday's close SPY (705.29 vs
200-day 733.24), QQQ (640.57 vs 685.27), IWM, DIA, XLK and XLI were all under it; only XLV was above. That is the rule
working as designed, not a fault. C2's one signal (XLV, Dec 10) got no fill: the 0.30-delta strike had almost no
trading (AUDIT_LOG Dec 10). C2 signals vs fills this week: XLV 1 / 0, DIA 0, XLK 0, XLI 0.

### Fill cost vs mid (BACKLOG #14)

| Order | First-try mid | Filled | Cost vs mid |
| --- | --- | --- | --- |
| B SPY open Dec 4 | 1.17 credit | 0.90 | $27 |
| B QQQ open Dec 4 | 1.29 | 1.01 | $28 |
| B QQQ close Dec 9 (Fed day) | 1.33 debit | 1.76 | $43 |
| B SPY close Dec 9 (backup, mid) | 1.50 | 1.50 | $0 |
| B SPY open Dec 10 | 1.00 | 0.92 | $8 |
| B QQQ open Dec 10 | 1.12 | 1.12 | $0 |
| D SPY open Dec 7 | 1.11 | 0.86 | $25 |
| D QQQ open Dec 7 | 1.05 | 1.20 | -$15 (better than mid) |
| D SPY close Dec 10 | 2.25 | 2.23 | -$2 |
| D QQQ close Dec 10 | 1.70 | 1.71 | $1 |
| D IWM open Dec 11 | 1.01 | 0.95 | $6 |
| E QQQ open Dec 8 (debit) | 3.18 | 3.51 | $33 |

12 spread fills cost $154 vs mid in total, ~$0.06 per leg each time a spread is opened or closed. The 4 closed round
trips average $26.75: that is the "paper" cost level of the backtests ($24 a round trip), 4x the "real" one ($6) and
2x the doubled one ($12). At paper-level costs the backtests say: C PF 1.16, C2 with TP 1.13, CW 1.93 cautious (1.05
harsh), B 0.70, D dip 0.55. Range -$15 to +$43, so the first-try mid itself is noisy (one fill came in $15 BETTER than
"mid"). B's break-even is ~$14 per round trip; its two closed round trips cost $27 and $71.

### Backtest expectations vs live

| | Backtest (real option prices) | Live so far |
| --- | --- | --- |
| B Loose | 45 trades/yr, 60% wins, avg win +$55 / loss -$61, PF 1.35 real, 1.09 doubled | 2 closed, 0 wins, avg loss -$67.50 |
| C Big | 29/yr, 84% wins, PF 2.39 real, 1.93 doubled | 0 (no signals: under the 200-day) |
| C2 | 28/yr, PF 1.88 real, 2.33 with TP 50% | 0 (1 signal, unfilled) |
| CW | ~29/yr, cautious PF 2.85 real, 2.53 doubled | 0 (no signals) |
| D dip | PF 1.09 real, 0.88 doubled | 2 closed, 0 wins (both held through FOMC + CPI) |
| D breakout | PF 1.06 unseen at doubled cost | 5 trades, 1 win, PF 0.44 |
| D IBS | ~31 trades/yr/ticker, PF ~1.45 doubled (deciding 30 min early) | 2 open, 0 closed |
| E | no backtest possible (judgment) | 1 open, -$16.50 |

## 2. Robustness review

Versions evaluated in this review: C2 new ETFs 1 rule x 5 tickers x 2 exits x 4 costs; C2/C at $0.09 4 cells;
CW 6 versions x 2 fill-in methods x 4 costs; overnight 10 tickers x 2 versions x 3 costs + 30 sub-period cells.
About 220 numbers looked at, all in the CSVs. More looks means more chances of a lucky result; nothing was tuned.

### a. C2 re-check (C asked)

Checks the original test did not run:

1. Triple costs ($0.09 per leg, $18 per round trip) on the same 77 trades:

| C2 (DIA, XLK, XLV, XLI) | $0.03 | $0.06 | $0.09 | $0.12 (paper) | 2026 only at $0.09 |
| --- | --- | --- | --- | --- | --- |
| Rule exit (as tested Dec 5) | PF 1.88 | 1.50 | **1.18** | 0.91 | 0.66 |
| With TP 50% (live) | 2.33 | 1.87 | **1.47** | 1.13 | 1.01 |
| C, for comparison | 2.39 | 1.93 | 1.52 | 1.16 | 2.85 |

By ticker at $0.09 with TP: DIA 1.15 (27 trades), XLK 1.15 (24), XLV 5.14 (14), XLI 4.54 (12). The two tickers with the
most trades are barely over costs; the two best have the thinnest options.

2. C's rules on 5 sector ETFs never used before (XLY, XLP, XLU, XLB, XLC: the rest of the SPDR sector family), real
option prices, Feb 2024 - Nov 2026:

| | Signals | Priced | No price (a leg never traded) | Over $450 cap | PF real / doubled / $0.09 | Avg (real) |
| --- | --- | --- | --- | --- | --- | --- |
| 5 new ETFs | 131 | 18 | 100 | 13 | 2.85 / 2.05 / 1.40 | +$17.1 |
| XLY | 28 | 9 | 18 | 1 | 2.66 / 2.09 / 1.62 | +$21.9 |
| XLP | 21 | 4 | 14 | 3 | all 4 won at real cost | +$17.0 |
| XLU | 25 | 3 | 18 | 4 | 1.10 / 0.70 / 0.40 | +$1.3 |
| XLB | 30 | 0 | 25 | 5 | - | - |
| XLC | 27 | 2 | 25 | 0 | 7.33 / 3.17 / 1.78 | +$19.0 |

Only the strike closest to 0.30 delta was fetched (no fallback grid), so a few more might price with a neighbor strike.
Where it could be priced the signal still earned money (2024-25 PF 6.42, 2026 0.55 on 3 trades), but 86% of signals
could not be traded at all: these options are too thin for C's $5, 0.30-delta spread.

3. TP closes this week vs the backtest: none. C2 had no open spreads, so the take-profit never ran live.

**Verdict: keep on watch.** C2 clears triple costs only because of the take-profit (1.47; 1.18 without), is break-even
in 2026 at $0.09, and its real weak spot is liquidity: the best tickers (XLV, XLI) have the thinnest options, the
first live signal did not fill, and similar ETFs are mostly untradeable. Suggested retire test (C decides): retire if
most of its first ~10 signals go unfilled, or its fills cost more than ~$0.09 a leg vs mid.

### b. CW re-check

Neighbors on C's exact 81 priced trades, real option prices. $7.50 is not a listed width (SPY/QQQ/IWM strikes are $1
apart), so $7 and $8 bracket it. Trades a version could not price are filled in two ways: "cautious" = the research
night's method (a C loser loses risk-ratio x as much, a winner earns the same); "harsh" = a missing loser loses the
full average risk, a missing winner earns $0.

| Version | Filled in | Avg risk | Cautious PF real / doubled / $0.09 | Harsh PF doubled | Worst DD (cautious) | Cautious doubled 2024-25 / 2026 |
| --- | --- | --- | --- | --- | --- | --- |
| C: 0.30 delta, $5 | 0 | $404 | 2.39 / 1.93 / 1.52 | 1.93 | -$762 | 1.52 / 3.84 |
| 0.30 delta, $7 | 5 | $574 | 2.79 / 2.38 / 1.99 | 1.36 | -$978 | 1.67 / 6.70 |
| 0.30 delta, $8 | 9 | $660 | 3.28 / 2.83 / 2.41 | 1.19 | -$876 | 1.89 / 9.11 |
| **CW live: 0.30 delta, $10** | 6 | $835 | **2.83 / 2.52 / 2.21** | 1.27 | -$1,386 | 1.69 / 8.17 |
| 0.40 delta, $10 | 2 | $763 | 2.54 / 2.33 / 2.12 | 2.29 | -$1,741 | 1.62 / 6.64 |
| 0.40 delta, $5 | 2 | $359 | 1.83 / 1.57 / 1.33 | 1.53 | -$1,352 | 1.09 / 5.33 |

- Reproduces the original: CW cautious 2.83 / 2.52 vs 2.85 / 2.53 on Dec 5.
- Every neighbor is profitable at doubled cost with both fill-in methods; under the harsh one $8 (1.19) and $10 (1.27)
  get close to the line, because the deeper puts often did not trade (5-9 of 81 trades unpriced).
- Most of the edge came in 2026 (29 trades); 2024-25 alone at doubled cost is 1.69 cautious, 1.01 harsh.
- The 0.40-delta short puts trade more (only 2 unpriced) and hold up under the harsh method (2.29), but with the
  biggest drawdown (-$1,741). Seen after the fact: a candidate idea, not a proposal.
- Live fills: CW has made no trades yet, so its deeper-put fills cannot be compared with C's.

**Verdict: keep.** The $10 shape is not a lucky single setting: all nearby widths and the 0.40-delta version pass.
Watch item: the deeper put's fill vs mid on CW's first trades (thin strikes are the one way this can fail).

### c. D's IBS part

- Live: 2 entries (QQQ 3 shares, IWM 9 shares, both Dec 7), 0 exits; -$77.13 at Friday's close. Both hit the 5-day
  limit Monday. Backtest: ~31 trades a year per ticker (~124 for 4 tickers), PF 1.5-1.7 at doubled cost at the close,
  ~1.45 deciding 30 min early. With 2 open max and 5-day holds, live can do at most ~2 entries a week.
- SPY skipped for the breakout on 4 of 5 days (Dec 7, 9, 10, 11). On Dec 9-11 the 2-open cap was full anyway, so
  the guard cost at most one entry (Dec 7). DIA was skipped 4 times by the 2-open cap (IBS 0.01-0.12).
- Timing gap (known): at Wednesday's close IBS was QQQ 0.88 / IWM 0.82, so the research's close rule would have sold
  both for +$44.94; the live run decides ~35 min earlier (0.07 / 0.13) and held. Today they sit at -$77.

### d. This week's research: pass/weak ideas re-checked

Only one idea passed this week (#8). Fails (#11, #19, #24, #10) need no re-check.

#8 overnight hold after a down day (buy the close, sell the next open). Researcher: 4 index ETFs, unseen 2017-26,
PF 1.11-1.17 at doubled cost. Auditor: XLK, XLI, XLV over 2 years. New here:

| Check | Result |
| --- | --- |
| 10 sector ETFs never used, 2017-2026 (XLK, XLV, XLI, XLF, XLE, XLY, XLP, XLU, XLB, XLC), doubled cost 0.02% | 9 of 10 profitable but only 4 clear 1.1 (XLU 1.30, XLI 1.18, XLK 1.17, XLB 1.12); XLC 1.09, XLP 1.09, XLF 1.06, XLY 1.02, XLE 1.01, XLV 0.99. Median 1.09 |
| Same, at 0.04% per round trip | 5 of 10 profitable (best XLU 1.16) |
| 2020-2022 on the 4 index ETFs, doubled cost | SPY 1.08, QQQ 1.05, IWM 1.10, DIA 1.03: none clears 1.1 |
| Index ETFs at 0.03% / 0.04% per round trip | SPY 1.13 / 1.08, QQQ 1.14 / 1.11, IWM 1.12 / 1.09, DIA 1.06 / 1.02 |
| Down day vs every night, sectors, doubled cost | down day better on 7 of 10 |

**Verdict: rejected.** The overnight drift is real (profitable almost everywhere) but too thin to clear the lab's 1.1
bar in either new check: other tickers median 1.09, 2020-22 1.03-1.10. Same reason B was rejected at 1.09. D's
overnight part (#23) should not be built as a strategy; if C still wants it, only as a tiny live test of auction fills.

### e. B probation (retire if its first 10 closed trades cost more than ~$14 per spread vs mid, or PF < 1)

| | Closed trades | Avg cost per round trip vs mid | PF | Status |
| --- | --- | --- | --- | --- |
| B Loose | 2 of 10 | $49 ($27, $71) | 0.00 | too early; failing both tests so far |

The two newest B entries cost $8 and $0 vs mid, so the average may come down. Next B exits: Tue Dec 15.

## 3. Outside clock (cron-job.org -> clock.yml)

| Day | Clock ticks (of 132) | Morning numbers | E executor | D Wild checks (of 36) | Trader (acting run) | Refresh |
| --- | --- | --- | --- | --- | --- | --- |
| Mon Dec 7 | 132 (3 stuck "queued" at GitHub, 19:15-19:25 UTC) | 1 | 4 | 35 (19:15 missed) | 20:20 UTC | 1 |
| Tue Dec 8 | 132 | 1 | 4 | 36 | 20:20 | 1 |
| Wed Dec 9 | 132 | 1 | 4 | 36 | 20:20 | 1 |
| Thu Dec 10 | 132 | 1 | 4 | 36 | 20:20 | 1 |
| Fri Dec 11 | 131 (21:55 UTC tick missing; nothing was due) | 1 | 4 | 36 | 20:20 | 1 |

No missed weekday. Every job ran on time from the clock; runs start with no delay. 2 failed runs all week (D Wild
crash at the open Dec 7, fixed; scalper YAML on push Dec 11, fixed). GitHub's own timer still fires 60 extra runs
overnight (harmless: trader "outside window", no orders). The 3 stuck clock runs from Dec 7 still show "queued".

## 4. Audit items

| Item | Status |
| --- | --- |
| GitHub timers never fired (Dec 4-5, medium) | **Fixed** by the outside clock: every weekday job ran Dec 7-11 |
| Script gave up on a rule exit (Dec 9, medium) | Fixed; the new exit retries are still untested live (Dec 10 exits filled in 1 step). Keep the 12:38 PM backup on |
| Two strategies' legs collided (Dec 11, medium) | Fixed Dec 11 (picker skips a clashing expiration); no trades since to see it live |
| Refresh: VIX, SPY 1h/15m (Dec 8) | Open: done by hand in this review; daily SPY/QQQ/IWM/DIA fixed |
| C2 XLV thin strike (Dec 10); D DIA no fill (Dec 7) and holiday strikes (Dec 11) | Open (rules). Same root cause as the C2 new-ETF test: thin strikes. Proposal 2 below |
| IBS decides 35 min early (Dec 7, Dec 9) | Open (known; scored against the lower expectation) |
| E can only buy 5 of its 10 names (Dec 11) | Open: BACKLOG #22 waits on C |
| GitHub's late overnight timer (Dec 8) | Open, harmless until phone alerts are set up |
| Trader's first-try mid vs real trades (Dec 5) | Open: one fill this week came in $15 better than "mid" |
| Stale option marks in Alpaca (Dec 9) | Not a bug: judge spreads by quote mids |

## 5. Proposals for C (C decides in chat; nothing was changed)
1. Keep C2 and CW running; no changes. CW passed its neighbor check (keep). C2 stays on watch with a clear retire
   test: retire if most of its first ~10 signals go unfilled or fills cost more than ~$0.09 a leg.
2. Fix thin strikes the honest way (new BACKLOG #25): when the 0.30-delta strike has no bid / tiny open interest, or
   no partner strike (holiday weeks), use the nearest strike within $1-2 that has a bid and a partner. It affects C2,
   D and next week's Dec 24/31 expirations. The evening research can test it first on the saved option bars.
3. Drop the D overnight idea (#23): #8 is rejected. For D's every-day goal the IBS part is the only lead; give it 3-4
   more weeks before judging (it needs 15+ closed trades).

## 6. Backlog changes
#8 rejected; #16 (CW) confirmed; #15 (C2) on watch; #2 TP note ($0.09: 1.47 vs 1.18); #14 updated with 11 live fills;
new #25 (thin-strike guard, priority 1); #23 to priority 3; #18 stays priority 1.

Paper trading only. Not financial advice.
