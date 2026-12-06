# Research night: every idea on the list, tested at once (Sat Dec 5, 2026)

C asked to test everything now instead of one idea per weekday. Code: `lab/night_tests.py` (no new option data),
`lab/night_options.py` (real option prices). Data added: `data/old/vix_daily_2006_2016.csv`,
`data/options/night_put_bars.csv` (21,170 daily option bars). Rules were the standard published ones, set before
looking. Costs as in every lab test: options $0.03/leg round trip (real), doubled $0.06, paper $0.12; shares 0.01%
and 0.02% per round trip. Pass = profitable on unseen/newer data with PF > 1.1 at doubled costs, and most nearby
settings profitable. PF = dollars won per dollar lost.

## Verdicts

| # | Idea | Verdict | Key numbers |
| --- | --- | --- | --- |
| 16 | **C with $10-wide spreads** (same short put, long $10 lower) | **pass (candidate)** | Cautious: PF 2.85 real / 2.53 doubled / 1.94 paper (C today: 2.39 / 1.93 / 1.16); avg +$45.6 a trade vs +$20.9; worst drawdown -$1,375 vs -$762; risk ~$835 a trade |
| 16 | B with $10-wide spreads | weak, not enough | Cautious: PF 1.33 real / 1.17 doubled (B today 1.35 / 1.09); 2024-25 at doubled costs 1.02 |
| 2 | Take profit at 50% of the credit (no stop) | weak pass for C2, no change for C | C2: PF 1.88 -> 2.33 (doubled 1.50 -> 1.87), all nearby settings (40-60%) better. C: 2.39 -> 2.38 |
| 2 | Stop loss at 2x the credit | fail | Hurts C2 badly (PF 1.88 -> 1.21) and C in most settings (1.5x: 1.57, 3x: 1.83) |
| 6b | Fear gauge: only trade when VIX > 20 | fail as a filter | C does best when VIX > 20 (PF 6.27, 25 trades) but is still good below (1.70, 56 trades). C2 is the opposite (1.20 above, 2.33 below). No rule that holds for both |
| 6a | Buy after a VIX spike (shares) | fail | 2007-2016: median PF 1.49; 2017-2026 (newer): median 1.04, only 39% of settings over 1.1 |
| 7 | Turn of the month (shares) | pass on shares | Newer 2017-2026: 100% of settings profitable, median PF 1.58; older 2007-2016 weaker (median 1.14) |
| 7 | Turn of the month (put spreads) | fail | PF 1.44 real / 1.24 doubled, but 2024-25 0.94 and 2026 5.98: all from one year; worst drawdown -$2,298 |
| 5 | IBS dip (shares) | **strong pass on shares** | 100% of 63 setting/ticker/period checks profitable at doubled costs; median PF 1.50 (2007-16) and 1.71 (2017-26); ~31 trades a year per ticker |
| 5 | IBS dip (put spreads) | fail | PF 1.04 real / 0.82 doubled: 1-3 day holds can't pay for option costs |

Versions counted: VIX split 4 thresholds x 3 strategies; exits 10 variants x 2; share tests 9 settings each x 3
ideas; option tests 1 version each (IBS, turn of month, $10 wide).

## 1. Wider spreads (#16), real option prices, same trades as C and B
The $10 version sells the same short put and buys the put $10 lower instead of $5: more credit (C: $1.65 vs $0.96),
risk ~$835 instead of ~$405.

Warning found and handled: 6 of C's 81 trades (and 10 of B's 125) had no price for the deeper long put on the entry
day, and they included C's two worst losers (-$408 and -$209 on the $5 version). Raw results without them looked far
too good (C PF 7.97). The cautious numbers below fill those trades in: a $5 loser loses 2.05x as much at $10 (the
risk ratio), a $5 winner earns the same (ignoring the extra credit).

| | Trades | Avg ($5) | PF ($5) | Avg ($10) | PF ($10) | Worst DD ($5 / $10) | $10 PF 2024-25 / 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C, real costs | 81 | +$20.9 | 2.39 | +$45.6 | 2.85 | -$762 / -$1,375 | 1.91 / 9.67 |
| C, doubled | 81 | +$14.9 | 1.93 | +$39.4 | 2.53 | -$810 / -$1,405 | 1.70 / 8.17 |
| C, paper costs | 81 | +$2.9 | 1.16 | +$26.8 | 1.94 | -$906 / -$1,517 | 1.31 / 5.50 |
| B, real costs | 125 | +$8.5 | 1.35 | +$14.1 | 1.33 | -$844 / -$1,510 | 1.15 / 1.70 |
| B, doubled | 125 | +$2.5 | 1.09 | +$7.9 | 1.17 | -$898 / -$1,744 | 1.02 / 1.50 |

On the 75 C trades priced both ways: $5 total +$2,242, $10 total +$4,905. Why it helps: the costs are per leg, so a
spread that collects more credit per leg keeps more after costs (break-even cost per leg $0.135 -> about $0.30).
Caveats: one version only ($10, no $7.50 or 0.40-delta check yet); the deeper puts trade thinly (that's why 6 had no
price), so live fills may be worse; twice the risk per trade, so three open C trades could put ~$2,500 of a $5,000
virtual bankroll at risk.

## 2. Exits for C and C2 (#2), real option bars, checked at each daily close

| | Rule exit (live) | TP 50% | TP 40% | TP 60% | Stop 2x | TP 50% + stop 2x |
| --- | --- | --- | --- | --- | --- | --- |
| C, PF real | 2.39 | 2.38 | 2.40 | 2.44 | 2.24 | 2.50 |
| C, worst DD | -$762 | -$775 | -$775 | -$762 | -$537 | -$550 |
| C2, PF real | 1.88 | 2.33 | 2.21 | 2.07 | 1.21 | 1.50 |
| C2, PF doubled | 1.50 | 1.87 | 1.75 | 1.66 | 0.99 | 1.22 |

Daily closes only: intraday the take-profit would trigger a bit earlier and stops more often.

## 3. Fear gauge split (#6b): VIX on the entry day, real costs

| | VIX > 20: trades / PF / avg credit | VIX <= 20: trades / PF / avg credit |
| --- | --- | --- |
| C | 25 / 6.27 / $0.97 | 56 / 1.70 / $0.96 |
| C2 | 24 / 1.20 / $0.79 | 53 / 2.33 / $0.91 |
| B | 36 / 1.38 / $1.16 | 89 / 1.33 / $0.97 |

## 4. Share signals (#7, #6a, #5): main setting, 0.01% cost

| Idea | Period | SPY PF | QQQ PF | IWM PF | DIA PF |
| --- | --- | --- | --- | --- | --- |
| Turn of month | 2007-2016 | 1.17 | 1.26 | 1.04 | - |
| Turn of month | 2017-2026 | 1.93 | 1.78 | 1.34 | 2.00 |
| VIX spike buy | 2007-2016 | 3.08 | 1.93 | 2.46 | - |
| VIX spike buy | 2017-2026 | 0.85 | 1.10 | 0.81 | 0.79 |
| IBS dip | 2007-2016 | 1.89 | 1.42 | 1.60 | - |
| IBS dip | 2017-2026 | 1.83 | 2.18 | 1.51 | 1.68 |

Robustness (doubled cost, all 9 nearby settings x tickers): IBS 100% profitable in both periods; turn of month 89%
(older) / 100% (newer); VIX spike 96% / 64%.

## 5. Option-price tests of the share ideas (Feb 2024 - Nov 2026)

| Idea as a $5 put spread | Trades | Win % | Avg | PF real | PF doubled | PF paper | Worst DD | PF 2024-25 / 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IBS dip | 295 | 65 | +$1.0 | 1.04 | 0.82 | 0.50 | -$1,969 | 0.93 / 1.40 |
| Turn of month | 119 | 71 | +$14.0 | 1.44 | 1.24 | 0.89 | -$2,298 | 0.94 / 5.98 |

## What this means
1. Biggest find: **C with $10-wide spreads** made about twice as much per trade and held up even at paper-level
   costs. It's one version and riskier per trade, so it's a candidate for a paper clone ("C-wide"), not a change to C.
2. **IBS dip works on shares, not options.** On shares it trades ~31 times a year per ticker (about every other day
   across 4 tickers) with costs of a cent or two: a strong lead for D's "trades almost every day" goal (#17), as
   a share strategy like D's breakout part.
3. Take-profit at 50% is a small, consistent gain for C2; stops hurt. VIX filter and VIX-spike buy: no.

Paper trading only. Not financial advice.
