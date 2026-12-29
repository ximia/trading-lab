# BACKLOG #31: crash guard for the downtrend share dips (evening research, Mon Dec 28 2026)

Code: `lab/crash_guard.py` (`python -m lab.crash_guard`, ~3 seconds, daily data only).
Data: SPY, QQQ, IWM, DIA daily bars 1993-2026 (`data/old/*_1993_2005.csv` + `data/old/*_daily_2006_2016.csv` +
`data/*_daily.csv`, chained by daily returns, dividends in). CSVs: `results/2026-12-28-crash-guard-summary.csv`
(every version, period, cost), `-tickers.csv` (per ticker), `-trades.csv.gz` (every trade).

## Question
#27 showed dip buys in shares still pay when the index is under its 200-day, and the weekly review confirmed it on
1993-2005, but in the 2000-02 crash QQQ's dips kept failing: QQQ traded alone, fully invested, fell 30% (C's RSI rule)
to 46% (D's IBS rule). Can a simple guard cut that drawdown and keep most of the profit? #29 (a D part buying C's
signal under the 200-day) waits on this.

## Set-up (fixed before any result)
| Item | Setting |
| --- | --- |
| Base rules | `rsi` = C's signal, RSI(2) < 10, sell at the first close over the 5-day average or after 10 days (the #29 proposal). `ibs` = D's live rule, IBS < 0.2, sell at IBS > 0.8 or after 5 days. Entries only when the close is under its 200-day |
| Guards (10 + none) | depth X: skip when the close is more than X% under its 200-day (10, 15, 20). streak K/N: after K losing trades in a row on that ticker, skip N trading days (K 2, 3; N 10, 20). stop S: sell at the close once it is S% under the entry (3, 5, 8) |
| Versions tried | 2 rules x 11 = **22** |
| Build / unseen | entries 1993-2016 / 2017-2026 |
| Costs | 0.02% a round trip (doubled, judged), 0.05% stress |
| Drawdown | per ticker traded alone, fully invested, compounding (the #27 measure); plus a $ book: $2,500 a trade, all 4 tickers, at most 2 open (D's IBS cap) |
| Pick | among the 10 guards, those keeping 90%+ of no guard's build median PF; then the smallest worst drawdown on build |
| Pass | pick on unseen: median PF > 1.1, 3+ of 4 tickers profitable, worst drawdown smaller than no guard's, and more than half of the other settings of the same guard type profitable unseen AND cutting the build drawdown |

## Result
Both picks are depth guards: **IBS: skip when more than 10% under the 200-day. RSI: skip when more than 15% under.**

| Rule + guard | Build PF (median, 4 tickers) | Build worst drawdown | Unseen PF | Unseen worst drawdown | Tickers profitable (unseen) | Nearby | Rule verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IBS, no guard | 1.75 | -46.1% (QQQ) | 2.43 | -11.0% | 4 of 4 | - | - |
| **IBS, depth 10%** | **2.07** | **-16.0%** | **1.85** | **-8.8%** | 4 of 4 | 2 of 2 | **PASS** |
| RSI, no guard | 1.55 | -30.1% (QQQ) | 1.47 | -24.6% | 4 of 4 | - | - |
| **RSI, depth 15%** | **1.56** | **-24.3%** | **1.66** | **-24.3%** | 3 of 4 (DIA 0.98) | 2 of 2 | **PASS (thin)** |

The same in dollars, D's size ($2,500 a trade, at most 2 open, doubled cost):

| Rule + guard | Build total | Build worst $ drawdown | Unseen total | Unseen worst $ drawdown | 2000-02 worst $ drawdown |
| --- | --- | --- | --- | --- | --- |
| IBS, no guard | $7,838 | -$1,536 | $4,682 | -$398 | -$1,536 |
| IBS, depth 10% | $7,058 | -$704 | $2,879 | -$378 | -$704 |
| RSI, no guard | $4,206 | -$821 | $1,865 | -$830 | -$821 |
| RSI, depth 15% | $2,669 | -$997 | $1,491 | -$830 | -$997 |

All 22 versions, doubled cost (median PF / worst single-ticker drawdown):

| Guard | IBS build | IBS unseen | RSI build | RSI unseen |
| --- | --- | --- | --- | --- |
| none | 1.75 / -46.1% | 2.43 / -11.0% | 1.55 / -30.1% | 1.47 / -24.6% |
| depth 10% | 2.07 / -16.0% | 1.85 / -8.8% | 1.34 / -24.4% | 2.05 / -19.0% |
| depth 15% | 1.83 / -21.4% | 2.15 / -12.7% | 1.56 / -24.3% | 1.66 / -24.3% |
| depth 20% | 1.87 / -26.0% | 2.09 / -12.6% | 1.34 / -24.3% | 1.47 / -24.6% |
| streak 2 / 10d | 1.84 / -41.3% | 2.28 / -12.0% | 1.46 / -27.6% | 1.43 / -24.6% |
| streak 2 / 20d | 1.84 / -31.4% | 2.13 / -15.1% | 1.43 / -27.6% | 1.45 / -24.6% |
| streak 3 / 10d | 1.84 / -37.1% | 2.33 / -12.7% | 1.55 / -35.7% | 1.47 / -24.6% |
| streak 3 / 20d | 1.81 / -30.9% | 2.40 / -13.7% | 1.55 / -30.1% | 1.47 / -24.6% |
| stop 3% | 1.64 / -50.2% | 1.87 / -11.0% | 1.33 / -35.3% | 1.53 / -19.1% |
| stop 5% | 1.65 / -51.8% | 1.93 / -13.0% | 1.39 / -32.7% | 1.53 / -20.3% |
| stop 8% | 1.72 / -50.6% | 2.20 / -11.0% | 1.47 / -30.6% | 1.59 / -23.8% |

At the 0.05% stress cost the picks keep unseen PF 1.79 (IBS) and 1.62 (RSI, DIA 0.95).

## What it means (plain words)
1. **Stops make it worse.** A 3-8% stop sold the dips near the bottom: build drawdowns got deeper (IBS -50% to -52%)
   and profit fell. Do not add a stop to these share dips.
2. **The depth guard works like insurance, not like an edge.** The trades it skips (index more than 10% under its
   200-day) made money on average in both periods (IBS build PF 1.34-1.52, unseen 2.36+). They are just wild: in a
   slow crash (2000-02, 2008) they come in strings that dig a deep hole first. Skipping them cut D's IBS drawdown in
   2000-02 from -$1,536 to -$704 at D's size. The premium: in 2017-26 (fast V-shaped crashes: 2020, 2022) the deep
   dips were the best trades, so the guard gave up $1,803 of $4,682 (39%) and PF fell from 2.43 to 1.85.
3. **It does not help in a fast crash.** In Feb-Mar 2020 the first dips came while the index was only a little under
   its 200-day, so no depth setting stopped them (RSI rule's worst unseen drawdown -24.6% vs -24.3%).
4. **The RSI pass is thin.** It meets the pre-set rule, but its unseen drawdown improvement is 0.3 points (noise), DIA
   turned slightly negative (0.98), and at D's real size the dollar drawdown did not shrink at all (build -$997 vs
   -$821; unseen -$830 both) while it cost 37% of the build profit. I rate it weak for #29.
5. **A test the unseen years cannot do.** 2017-26 had no slow, grinding crash like 2000-02 or 2008, so the guard's
   main job was only tested on the build years. The unseen check shows it does not break the rule; it cannot show
   it saves money in the next slow crash.

Side note (not a pick, chosen after looking, so it would count as a new test): "after 3 IBS losses in a row on a
ticker, pause 20 days" cost almost nothing in 2017-26 (PF 2.40 vs 2.43, same $ drawdown) and cut the build dollar
drawdown from -$1,536 to -$873 with a higher build total ($9,034). Worth a proper test (BACKLOG #34).

## Verdict
- **IBS depth 10% guard: PASS (candidate)** until the auditor and the Saturday review re-check it. If it holds, a
  proposal for C: D's live IBS part skips new buys while the index is more than 10% under its 200-day. Cost ~$180 a
  year of the 2017-26 profit at D's size, saves ~$830 of drawdown in a 2000-02-type crash. Right now no ticker is
  close (SPY +0.7%, QQQ -1.2%, DIA -0.2%, IWM -4.1% vs their 200-days), so it would change nothing today.
- **RSI depth 15% guard: PASS by the rule, weak in substance.** #29's RSI part still has no guard that cuts the
  dollar drawdown at D's size; the simplest protection is the size itself ($2,500 a trade, 2 open, D's $4,000 floor).
- No rules, jobs or live strategies changed. C decides any rule change in chat.
