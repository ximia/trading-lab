# Weekly review, Sat Dec 5, 2026

Week covered: the lab's first trading day, Fri Dec 4 (paper trading started that day). Sources: Alpaca paper account
(orders, fills, fee activities, positions, closing option quotes), `ledger/trades.csv`, the week's `results/` files.
Extra robustness checks: `python -m lab.weekly_robust` -> `results/2026-12-05-robustness.csv`.

## 1. Scoreboard since Dec 4 (paper)

Too few trades to judge anything: 0 closed trades (the lab needs 30 per strategy).

| | A Small | B Loose | C Big | Total |
| --- | --- | --- | --- | --- |
| Bankroll | $2,000 | $5,000 | $5,000 | $12,000 |
| Closed trades | 0 | 0 | 0 | 0 |
| Open spreads | 0 | 2 | 0 | 2 |
| Win rate, avg win, avg loss, PF | - | - | - | - |
| P/L (open spreads at closing mid, after fees) | $0 | -$11.73 | $0 | -$11.73 |
| % of bankroll | 0% | -0.23% | 0% | -0.10% |
| Entry cost vs mid (no round trips yet) | - | $27.50 per spread | - | $27.50 |
| Worst drawdown (one daily mark) | $0 | -$11.73 | $0 | -$11.73 |
| Open risk | $0 | $809 | $0 | $809 |
| Virtual account value | $2,000.00 | $4,988.27 | $5,000.00 | $11,988.27 |

B's open spreads at the Dec 4 close (last quotes 4:14:59 PM ET):

| Spread | Credit | Short bid/ask | Long bid/ask | Mid now | P/L at mid | Close at natural |
| --- | --- | --- | --- | --- | --- | --- |
| SPY Dec 18 711/706 put | 0.90 | 5.75 / 5.81 | 4.90 / 4.91 | 0.875 | +$2.50 | -$1.00 |
| QQQ Dec 18 634/629 put | 1.01 | 7.95 / 8.14 | 6.76 / 7.03 | 1.15 | -$14.00 | -$37.00 |

Alpaca's own position view uses last trades instead of quotes and shows -$51 on these two spreads.
SPY closed 728.08 (2.3% above the 711 short strike), QQQ 654.41 (3.1% above 634). B's 3-day exit: Wed Dec 9 (Fed day).

### Ledger check
- Ledger = Alpaca: 3 rows (test round trip -$22, closed; B SPY and QQQ open). Every fill price matches. No missing rows.
- No other orders, no open orders, positions = B's 4 legs exactly.
- Fees (posted Dec 4-5, not in the ledger): $0.45 total = OCC $0.24 + ORF $0.12 + REG $0.06 + TAF $0.02 + CAT $0.01.
  Split: B ~$0.23 (4 contracts, 2 sales), test ~$0.22. Cash $100,168.55 = $100,000 - $22 + $90 + $101 - $0.45. Checks out.

### Fill cost vs mid (BACKLOG #14)
The trader always sends its first limit at the mid of the quotes it sees, so Alpaca's order history gives the mid at
order time without any code change.

| Order | Mid at first try | Steps | Filled | Cost vs mid |
| --- | --- | --- | --- | --- |
| B SPY open (12:29 PT) | 1.17 credit | mid -> halfway 0.93 -> natural 0.78 | 0.90 | $27 |
| B QQQ open (12:32 PT) | 1.29 credit | mid -> halfway 0.94 | 1.01 | $28 |
| test open ($1 spread) | 0.27 | 3 steps | 0.12 | $15 |
| test close | 0.24 debit | 2 steps | 0.34 | $10 |

- B paid ~$0.14 per leg on the entry alone. B's whole round-trip break-even is ~$0.07 per leg ($14 per spread).
- Caveat: real trades in these contracts were sparse (1-3 per 5 minutes), so the true mid is uncertain. Trades at
  12:35-12:40 PT priced the spreads near 1.00 (SPY) and 1.04 (QQQ); against those the cost was ~$10 and ~$3. The
  trader's mid may sit high if it reads Alpaca's free "indicative" option feed (Alpaca says those quotes are
  modified). Either way, fills are the number that decides B.

### Backtest expectations (real option prices Feb 2024 - Nov 2026, 1 contract)

| | Trades a year | Win % | Avg trade (real / paper costs) | PF (real / paper) | Avg win / avg loss (real) | Time to 30 closed trades |
| --- | --- | --- | --- | --- | --- | --- |
| A Small | 15 | 61 | +$4.0 / -$14.0 | 1.43 / 0.27 | +$22 / -$24 | ~2 years |
| B Loose | 45 | 60 | +$8.5 / -$9.5 | 1.35 / 0.70 | +$55 / -$61 | ~8 months |
| C Big | 29 | 84 | +$20.9 / +$2.9 | 2.39 / 1.16 | +$43 / -$94 | ~1 year |

Live so far: 2 B entries in one day, credits 0.90 and 1.01 (backtest median 0.98). Nothing to compare yet.

## 2. Robustness review of this week's pass/weak ideas

Checks the evening researcher did not run. Nothing tuned. Versions evaluated in this review: 20 cost-sweep cells,
10 period cells, 8 B-on-other-ticker cells, 36 older-period cells, 12 breakout cells (86 in total; all reported).

### Doubled trading costs ($0.06 per leg round trip) and a cost sweep, real option prices

| Idea | $0.03 (researcher) | $0.06 (doubled) | $0.09 | $0.12 (paper, researcher) | Doubled: older / 2026 |
| --- | --- | --- | --- | --- | --- |
| A Small | PF 1.43, +$4.0 | PF 0.84, -$2.0 | 0.48 | 0.27 | 0.54 / 2.61 |
| B Loose | PF 1.35, +$8.5 | PF 1.09, +$2.5 | 0.88 | 0.70 | 1.11 / 1.06 |
| C Big | PF 2.39, +$20.9 | PF 1.93, +$14.9 | 1.52 | 1.16 | 1.52 / 3.84 |
| D dip | PF 1.09, +$2.4 | PF 0.88, -$3.6 | 0.70 | 0.55 | 0.75 / 1.19 |
| D dip SPY+QQQ only (#13) | PF 1.32, +$7.9 | PF 1.07, +$1.9 | 0.86 | 0.68 | 1.01 / 1.20 |

### Another ticker: B's exact rules on IWM and DIA (real option prices)
Same contracts D's study priced (B's entries are a subset of D's RSI < 30 entries, same 3-day exit).

| Ticker | Signals | Priced | Win % | Avg | PF | PF at doubled cost |
| --- | --- | --- | --- | --- | --- | --- |
| IWM | 83 | 68 | 54 | -$0.6 | 0.97 | 0.75 |
| DIA | 76 | 42 | 52 | -$10.5 | 0.73 | 0.61 |
| Both | | 110 | 54 | -$4.4 | 0.85 | 0.68 |

(older Feb 2024-Dec 2025: PF 0.63; 2026: PF 1.61)

### Another period: the signals on never-used 2007-2016 data (share moves, data/old/)
No option prices exist before 2024, so this checks the signal, not the spread.

| Signal | Ticker | Trades | Win % | PF at 0.01% / 0.02% cost | 2007-2009 PF | 2010-2016 PF |
| --- | --- | --- | --- | --- | --- | --- |
| classic (A, C) | SPY | 72 | 72 | 1.74 / 1.72 | 2.60 | 1.55 |
| classic (A, C) | QQQ | 83 | 70 | 1.60 / 1.58 | 1.75 | 1.55 |
| classic (A, C) | IWM | 73 | 77 | 1.64 / 1.62 | 2.31 | 1.41 |
| loose (B) | SPY | 280 | 57 | 1.35 / 1.33 | 1.67 | 1.14 |
| loose (B) | QQQ | 271 | 54 | 1.21 / 1.19 | 1.27 | 1.16 |
| loose (B) | IWM | 280 | 56 | 1.21 / 1.20 | 1.30 | 1.15 |

The classic signal holds up in every ticker and sub-period. The loose signal works on shares, but its edge per trade
(0.08-0.13% in 2010-2016) is about the size of option costs, which matches the real-price result.

### First-hour breakout (D's breakout part): doubled costs and another ticker
Round-1 best version (first-hour range, stop at the middle, target 2x risk, both sides).

| Ticker | Built Dec 2024-Jan 2026 | Unseen Feb-Dec 2026 | Unseen at doubled cost (0.02%) |
| --- | --- | --- | --- |
| SPY | 245 trades, PF 1.27 | 170 trades, PF 1.14, +3.1% | PF 1.06, +1.4% |
| QQQ (new) | 232 trades, PF 1.15 | 157 trades, PF 1.06, +1.6% | PF 1.01, +0.0% |

### Verdicts

| Idea | Researcher's verdict | Extra check | Weekly verdict |
| --- | --- | --- | --- |
| C Big: classic RSI-2, $5 put spreads | pass (PF 2.39) | doubled costs PF 1.93; signal on 2007-2016 PF 1.58-1.72 (all 3 tickers, all sub-periods) | **confirmed** |
| B Loose: loose RSI-2, $5 put spreads | weak (1.35) | doubled costs PF 1.09 (< 1.1); same rules on IWM 0.97, DIA 0.73 | **rejected** |
| A Small: classic RSI-2, $1 spreads | weak (1.43) | doubled costs PF 0.84; older period 0.54 | **rejected** (the spread size, not the signal: C trades the same signal) |
| First-hour breakout (D `wbo`) | weak pass (1.13) | QQQ unseen PF 1.06; SPY unseen at doubled cost 1.06 | **rejected** |
| D dip, SPY+QQQ only (#13) | proposal (1.32) | doubled costs PF 1.07; older period 1.01 | not enough: does not clear 1.1 |

Caveats: the 2024-2026 signal data was used in round 1 to choose the RSI-2 rules, so only the option prices and the
2007-2016 share data are truly unseen. "Doubled cost" is $12 per spread round trip; the Dec 4 entries alone cost
$27-28 against the trader's mid, so live costs may be worse than any column above.

## 3. Audit items

| Item | Status after this review |
| --- | --- |
| GitHub timers (medium) | Partly better: the 5-minute timer test fired on schedule twice on Sat (08:22 and 17:21 UTC), out of ~210 slots between 00:35 and 18:15 UTC. Schedules can run from this repo, but rarely. No weekday slot yet for the trader, D, E or morning numbers: Monday is the real test. Keep the Claude close check on as backup. Still open. |
| D study used share-move costs (low) | Answered by BACKLOG #1: D dip PF 1.09 at real option prices, 0.88 at doubled costs. Closed. |
| Ledger before Alpaca fees (low) | Reconciled: $0.45 on Dec 4 (B ~$0.23, test ~$0.22). Ledger stays before fees by design; the weekly review reconciles. Closed. |
| E entry past invalidation (low) | Fixed Dec 4 (with a test). 35 tests pass. |
| New (low): trader's mid vs real trades | The first-try mid (1.17 SPY, 1.29 QQQ) sat above real trades a few minutes later (~1.00, ~1.04; trades were sparse). Possibly the indicative quote feed. Watch it with more trades before changing anything. Open. |

## 4. Proposals for C (C decides in chat; nothing was changed)
1. Retire A Small. Its $1 spreads lose at doubled costs (PF 0.84) and at paper costs (0.27). C Big already trades the
   same classic signal, which this review confirmed.
2. Put B Loose on probation: keep it running to measure fills (it trades most often), and retire it if its first
   10 closed trades average more than ~$14 per spread in costs vs mid (its break-even), or PF is under 1.
3. D starts Mon Dec 7, and both of its parts failed the extra checks (dip PF 0.88 at doubled costs; breakout PF 1.06
   unseen on QQQ). Either pause D until a part passes, or run it knowing it is an experiment expected to lose.

## 5. Backlog changes
C confirmed; B, A and the breakout rejected; #14 (fill cost) moved to the top; #13 noted as not enough; new #15
(C's classic signal on DIA with real prices) and #16 (wider or deeper spreads so per-contract costs matter less).
See notes/BACKLOG.md.

Paper trading only. Not financial advice.
