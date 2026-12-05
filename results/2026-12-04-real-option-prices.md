# RSI-2 put spreads with REAL option prices (BACKLOG #1, round 1)

Evening research, Dec 4, 2026. Code: `lab/optreal.py`. Data: Alpaca daily option bars (29,003 bars, 1,222 put
contracts, saved in `data/options/rsi2_put_bars.csv`). Trades: `results/real_option_trades.csv`.

## Question
Earlier studies priced the spreads with a model (Black-Scholes + VIX) or with share prices. Do A, B, C and D's dip
still make money when every trade uses the real option prices of the day, Feb 2024 to Nov 2026?

## Method (nothing tuned: the live rules as they are)
- Signals: `lab.rsi2` rules at the daily close. A, C classic (RSI(2) < 10 above the 200-day avg; exit close > 5-day avg
  or 10 days). B loose (RSI(2) < 25, exit after 3 days). D dip (RSI(2) < 30, exit after 3 days; SPY, QQQ, IWM, DIA).
- Contract: Friday expiration closest to 14 days, short put ~0.30 delta, long put $5 lower (A: $1). Close early with
  2 trading days left. Skip an entry whose max risk breaks the limit (A $100, B/C/D $450), like the trader does.
- Prices: each leg's daily close (last trade) on the entry day and the exit day.
- The short strike was picked with Black-Scholes; the delta it really had (backed out of its price): median -0.286
  (middle half -0.297 to -0.274). Close to the live -0.30.
- Costs per spread, round trip: real = $6 ($0.03 per leg), paper = $24 ($0.12 per leg, Alpaca paper test).
- 646 signals: 539 priced, 64 not priced (a leg didn't trade that day; mostly QQQ and DIA), 43 skipped (limit or no
  credit). The model says the unpriced trades were slightly *better* than average, so leaving them out is not flattering.

## Results (1 contract per trade)

| Strategy | Trades | Win % | Avg real | Total real | PF real | Worst drawdown | Avg paper | PF paper | PF model (old way) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A Small ($1) | 41 | 61 | +$4.0 | +$165 | 1.43 | -$248 | -$14.0 | 0.27 | 1.64 |
| B Loose ($5) | 125 | 60 | +$8.5 | +$1,058 | 1.35 | -$844 | -$9.5 | 0.70 | 1.54 |
| C Big ($5) | 81 | 84 | +$20.9 | +$1,695 | 2.39 | -$762 | +$2.9 | 1.16 | 4.00 |
| D dip ($5, 4 tickers) | 292 | 58 | +$2.4 | +$693 | 1.09 | -$2,057 | -$15.6 | 0.55 | 1.26 |

Real prices are worse than the model for every strategy. Median credit on $5 spreads: $0.95-0.98 (risk ~$405).

Break-even cost (per leg, round trip) where the average trade hits $0: A $0.050, B $0.072, C $0.135, D $0.042.
The live B fills on Dec 4 were at natural (SPY) and halfway (QQQ), which costs more than the "real" level.

### By ticker and period (real costs; older = Feb 2024-Dec 2025, newer = 2026)

| Strat | Ticker | Older: n / avg / PF | Newer: n / avg / PF |
| --- | --- | --- | --- |
| A | SPY | 15 / +$3.2 / 1.63 | 5 / +$11.6 / 3.00 |
| A | QQQ | 16 / -$3.5 / 0.79 | 5 / +$23.0 / 11.45 |
| B | SPY | 42 / +$5.7 / 1.23 | 25 / +$3.0 / 1.13 |
| B | QQQ | 37 / +$12.7 / 1.49 | 21 / +$13.0 / 1.60 |
| C | SPY | 19 / +$32.2 / 8.37 | 11 / +$10.6 / 1.60 |
| C | QQQ | 16 / +$16.5 / 1.59 | 7 / +$36.1 / 20.46 |
| C | IWM | 17 / -$0.8 / 0.97 | 11 / +$42.0 / no losses |
| D | SPY | 47 / +$3.0 / 1.12 | 29 / +$8.5 / 1.40 |
| D | QQQ | 46 / +$9.5 / 1.35 | 22 / +$14.1 / 1.58 |
| D | IWM | 58 / -$6.9 / 0.77 | 30 / +$11.5 / 1.82 |
| D | DIA | 40 / -$13.3 / 0.64 | 20 / +$7.4 / 1.24 |

### Robustness checks (real costs)

| Check | Result |
| --- | --- |
| Hold 2 / 3 / 4 days, B | PF 1.12 / 1.35 / 0.94 (avg +$2.8 / +$8.5 / -$2.4) |
| Hold 2 / 3 / 4 days, D | PF 0.97 / 1.09 / 1.06 |
| D on SPY+QQQ only | 144 trades, avg +$7.9, PF 1.32, worst drawdown -$910 |
| D on IWM+DIA only | 148 trades, avg -$3.0, PF 0.90, worst drawdown -$1,613 |
| Priced at the day's average price (VWAP) instead of the close | A PF 0.54, B 1.03, C 1.03, D 0.84 |

The VWAP check matters: these trades sell puts on down days and buy them back on up days, so prices near the close
are much better than the day's average. The edge depends on trading close to the bell (the trader acts 10-40 min
before it). If a run starts late or early in the day, most of the edge is gone. Not yet measured: prices at the
trader's actual time (~30 min before the close).

Evaluations run: 4 strategies x 3 cost levels + 10 checks. Nothing was tuned, so no "lucky best version" risk from
this study itself, but the RSI-2 rules were chosen on 2024-2026 in round 1, so the older/newer split here is not
truly unseen data for the signal (only for the option prices).

## Verdict (lab rule: profitable on newer data, PF > 1.1, most nearby settings profitable)
- **C Big: PASS.** PF 2.39 real, still positive at paper costs (PF 1.16). 5 of 6 ticker/period cells profitable
  (IWM older PF 0.97).
- **B Loose: WEAK.** PF 1.35 at real costs but loses at paper costs (0.70) and with a 4-day hold (0.94). Works only
  with tight fills (break-even $0.07 per leg).
- **A Small: WEAK.** Small sample (41), QQQ older side lost, paper costs PF 0.27. Same as the sizing study: $1 spreads
  are too small for the costs. Fine as a low-risk baseline, not as an earner.
- **D dip: FAIL as built (PF 1.09 < 1.1).** SPY+QQQ part holds up (PF 1.32); IWM+DIA part loses (PF 0.90; older
  period PF 0.77 / 0.64). Worst drawdown -$2,057 is 41% of D's $5,000 bankroll.

## Proposals for C (rule changes need C's OK in chat)
1. D: trade the dip part on SPY and QQQ only (drop IWM and DIA), or let D's self-benching catch it live.
2. Track fill cost on every live trade (mid at order time vs fill) so the weekly review can compare it with the
   break-even numbers above.

## Next (round 2)
- Price entries/exits at ~30 min before the close with 30-minute option bars (sample of trades) to confirm the close-based numbers.
- Nearby short deltas 0.25 / 0.35 for C and B (needs new contracts).
