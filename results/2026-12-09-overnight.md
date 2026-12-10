# #8: Overnight hold (buy the close, sell the next open): PASS on shares, thin edge (candidate)

Evening research, Wed Dec 9, 2026. Code: `lab/overnight.py` (`python -m lab.overnight`).
Per-version file: `results/2026-12-09-overnight-versions.csv`; by year: `results/2026-12-09-overnight-by-year.csv`.
A candidate only until the auditor and the Saturday weekly review re-check it. No rules or jobs changed.

## Question
Index ETFs have made most of their gains between the close and the next open. Can D (C wants a part that trades
most days, BACKLOG #17) earn that with a market-on-close buy and a market-on-open sell, after costs?

## Setup (fixed before looking)
- Trade: buy at the official close, sell at the next official open. Return per night includes dividends:
  `open[t+1] x f[t+1] / (close[t] x f[t]) - 1`, f = adjclose / close.
- 6 versions: every night; only after a down day (close < previous close); only when IBS < 0.3 / 0.5 / 0.7
  (nearby settings); only when the close is above its 200-day average.
- Build (choose ONE version): 2007-2016, SPY, QQQ, IWM (data/old). Pick = best median profit factor at doubled cost.
- Check (unseen for this rule): 2017-2026, SPY, QQQ, IWM, DIA (data/, through Dec 9, 2026).
- Costs: 0.01% per round trip (lab standard for shares) and doubled 0.02%. Data check: no next-day open outside
  its day's range, 1 night with open = previous close in ~18,300.
- Numbers looked at: 84 version results + 14 context lines + 40 year results + 8 timing checks + 12 cost and
  4 weekend checks = ~160. More looks means more chances of a lucky winner: the year table below is the guard.

## Step 1: choose on older data (2007-2016), doubled cost

| Version | SPY PF | QQQ PF | IWM PF | Median |
| --- | --- | --- | --- | --- |
| down day | 1.12 | 1.14 | 1.11 | **1.117 (chosen)** |
| IBS < 0.5 | 1.08 | 1.15 | 1.12 | 1.117 |
| 200-day trend | 1.02 | 1.14 | 1.11 | 1.107 |
| IBS < 0.3 | 1.10 | 1.21 | 1.09 | 1.098 |
| IBS < 0.7 | 1.02 | 1.10 | 1.05 | 1.045 |
| every night | 1.00 | 1.07 | 1.04 | 1.036 |

"Down day" won by 0.0003 over IBS < 0.5: the older data can't really tell them apart. Both are checked below.

## Step 2: check on unseen data (2017-2026), doubled cost

| Version | SPY | QQQ | IWM | DIA | Nights/yr per ticker | Avg per night (SPY) | Worst drawdown (SPY) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **down day (chosen)** | **1.17** | **1.17** | **1.16** | **1.11** | ~113 | +0.041% | -21.4% |
| IBS < 0.5 | 1.29 | 1.23 | 1.22 | 1.14 | ~108 | +0.062% | -13.7% |
| IBS < 0.3 | 1.18 | 1.33 | 1.31 | 1.10 | ~68 | +0.042% | -12.7% |
| IBS < 0.7 | 1.23 | 1.21 | 1.21 | 1.16 | ~152 | +0.048% | -12.4% |
| 200-day trend | 1.19 | 1.19 | 1.23 | 1.13 | ~182 | +0.032% | -18.4% |
| every night | 1.10 | 1.12 | 1.16 | 1.10 | 250 | +0.022% | -33.0% |
| (buy and hold, no cost) | 1.17 | 1.18 | 1.09 | 1.16 | all days | +0.059% | -33.8% |
| (daytime only, open to close, 0.01%) | 1.02 | 1.04 | 0.93 | 1.00 | all days | +0.007% | -26.6% |

- Chosen version: all 4 tickers over 1.1 at doubled cost (median 1.17). Every nearby version is profitable on all 4.
- The daytime half (open to close) made about nothing: nearly all of the ETFs' gain came overnight, both periods.
- Worst drawdowns are for 100% of the money in one ticker every night it trades; D would use ~$2,500 a trade.

By year, chosen version, doubled cost (PF):

| Year | SPY | QQQ | IWM | DIA |
| --- | --- | --- | --- | --- |
| 2017 | 1.87 | 1.93 | 1.44 | 1.70 |
| 2018 | 1.18 | 1.36 | 1.29 | 1.22 |
| 2019 | 1.05 | 1.11 | 1.24 | 1.10 |
| 2020 | 1.04 | 1.04 | 1.16 | 1.05 |
| 2021 | 1.44 | 1.13 | 1.20 | 1.36 |
| 2022 | 0.99 | 1.01 | 0.93 | 0.87 |
| 2023 | 1.20 | 1.20 | 1.24 | 1.14 |
| 2024 | 1.27 | 1.46 | 1.11 | 0.92 |
| 2025 | 1.22 | 1.11 | 0.92 | 0.96 |
| 2026 | 1.31 | 1.19 | 1.63 | 1.48 |

34 of 40 ticker-years profitable; 2022 (bear market) was flat to losing on all four.

## Extra checks
- Deciding early: the trader runs ~35 min before the close. Using the 3:30 PM ET price to call "down day" (SPY, QQQ
  hourly bars Dec 2024-Dec 2026) agrees with the close rule 92-93% of days, and the results hold (doubled cost):
  SPY PF 1.32 vs 1.28 with the close rule, QQQ 1.16 vs 1.14. So a market-on-close buy placed ~3:25 PM ET works.
- Costs: the edge is thin. Gross gain per night is ~0.04-0.07%. Unseen PF (SPY, QQQ, IWM, DIA) at 0.03% per round
  trip: 1.13 / 1.14 / 1.12 / 1.06; at 0.04%: 1.08 / 1.11 / 1.09 / 1.02; at 0.05%: about break-even. Closing and
  opening auctions should cost little (no bid-ask spread paid), but this must be measured on live paper fills.
- In dollars: +0.04% net on $2,500 is about **$1 a night**. Over ~110 nights a year per ticker that is ~$110 a year
  per $2,500. Real, but small next to C's spreads.
- Seen after the fact (NOT a rule, would need its own test on older data first): Friday-to-Monday nights were weaker
  on 3 of 4 tickers (PF 0.89-0.95 vs 1.17-1.29 on other nights, unseen period).

## Verdict
PASS on shares under the lab's bar: chosen on 2007-2016, profitable on unseen 2017-2026 with PF > 1.1 at doubled
cost on all 4 tickers, and every nearby version profitable. But it is a thin edge (break-even near 0.05% per round
trip, ~$1 a night on $2,500) with a flat-to-losing bear year (2022). Candidate only until the auditor and the
Saturday weekly review re-check it.

If C wants it, the natural home is D as a second every-day part (proposal, C decides in chat):
- SPY, QQQ, IWM, DIA; on a down day (price ~3:25 PM ET under yesterday's close) buy ~$2,500 market-on-close
  (Alpaca time_in_force "cls"), sell market-on-open next morning ("opg"). Max 2 open. Tag e.g. `wov`.
- Must not clash with D's other share parts: IBS already holds shares overnight in the same tickers (skip a ticker
  IBS holds), and the breakout trades SPY in the day (it flattens at 3:45 PM ET; the overnight buy is at the close,
  the sell is at the open, so they don't overlap, but the wash-trade guard must cover it).
- First measure live fills: auction price vs the official close/open on paper.
