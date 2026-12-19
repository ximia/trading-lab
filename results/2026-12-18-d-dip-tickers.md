# BACKLOG #13: D's dip spreads on SPY+QQQ only? FAIL (keep all four tickers)

Evening research, Fri Dec 18, 2026. Code: `lab/d_dip_tickers.py` (tests: `tests/test_d_dip_tickers.py`).
Data: Alpaca daily option bars (saved earlier in `data/options/*.csv` + 9,240 new bars for 415 contracts in
`data/options/ddip_put_bars.csv`), daily stock bars in `data/`, VIX in `data/vix_daily.csv`, shares 2006-2016 in `data/old/`.
CSVs: `results/2026-12-18-d-dip-tickers-{trades,sets,nearby,shares}.csv`.

## The question
The Dec 4 real-price study found D's dip spreads (RSI(2) < 30, sell after 3 days, $5 put credit spread, ~0.30 delta)
made money on SPY+QQQ (PF 1.32 at real cost) and lost on IWM+DIA (0.90). The weekly review (Dec 5) re-checked it at
doubled cost (1.07) and left it as a proposal. But SPY+QQQ was picked after looking at all the data. Tonight's test
picks the tickers on the older part only and checks the newer part.

## How
- Same trades and contracts as `lab/optreal.py` (it reproduces the Dec 4 per-ticker numbers exactly: SPY 47 / +$3.0 /
  1.12, QQQ 46 / +$9.5 / 1.35, IWM 58 / -$6.9 / 0.77, DIA 40 / -$13.3 / 0.64 on Feb 2024 - Dec 2025 at real cost).
- Build (to pick): Feb 20, 2024 - Dec 31, 2025. Unseen (to check): Jan 1 - Dec 17, 2026 (Dec 18 option bars are
  not served yet).
- Costs per leg, round trip: $0.03 real, $0.06 doubled (the pass bar).
- Versions tried: 15 ticker sets (every mix of SPY/QQQ/IWM/DIA) + 8 nearby settings = **23**, plus 36 share cells as a check.
- One fix vs optreal: an exit can't cost more than the $5 width (11 of 2,703 priced trades had leg closes printed at
  different times that said more, up to $7.42).

## 1. Ticker sets (live rule 30 / 3): build picks, unseen checks (trades / avg $ / PF)

| Set | Build doubled | Build real PF | Unseen doubled | Unseen real PF |
| --- | --- | --- | --- | --- |
| **QQQ (pick)** | 46 / +3.5 / 1.12 | 1.35 | 24 / +15.2 / 1.63 | 1.95 |
| SPY+QQQ (the proposal) | 93 / +0.2 / 1.01 | 1.24 | 54 / +8.7 / 1.38 | 1.69 |
| SPY | 47 / -3.0 / 0.88 | 1.12 | 30 / +3.5 / 1.16 | 1.46 |
| all four (live) | 191 / -7.9 / 0.75 | 0.94 | 107 / +7.0 / 1.30 | 1.61 |
| IWM+DIA | 98 / -15.5 / 0.56 | 0.71 | 53 / +5.3 / 1.23 | 1.53 |

All 15 sets are in the sets CSV. 2026 was good for every set (13 of 15 over 1.1 at doubled cost, even IWM+DIA 1.23),
so the ticker choice added little: SPY+QQQ 1.38 vs all four 1.30.

## 2. Nearby settings (doubled cost PF; the live rule is 30 / 3)

| RSI(2) < / hold days | QQQ all | QQQ unseen | SPY+QQQ all | SPY+QQQ unseen | All four all | All four unseen |
| --- | --- | --- | --- | --- | --- | --- |
| 25 / 2 | 1.20 | 1.96 | 0.84 | 0.87 | 0.79 | 1.04 |
| 25 / 3 | 1.37 | 1.66 | 1.16 | 1.25 | 0.93 | 1.20 |
| 25 / 4 | 0.90 | 0.53 | 0.76 | 0.43 | 0.82 | 0.67 |
| 30 / 2 | 1.11 | 1.10 | 0.86 | 0.78 | 0.81 | 0.85 |
| **30 / 3** | **1.27** | **1.63** | **1.13** | **1.38** | **0.91** | **1.30** |
| 30 / 4 | 0.86 | 0.50 | 0.82 | 0.47 | 0.86 | 0.70 |
| 35 / 2 | 0.82 | 0.43 | 0.71 | 0.45 | 0.80 | 0.63 |
| 35 / 3 | 0.98 | 0.85 | 0.94 | 0.87 | 0.87 | 1.03 |
| 35 / 4 | 0.90 | 0.51 | 0.71 | 0.40 | 0.82 | 0.69 |

Neighbors profitable at doubled cost: QQQ 3 of 8 (all years and unseen), SPY+QQQ 1 of 8. The edge sits on one narrow
peak (hold exactly 3 days, RSI 25-30); holding 4 days flips from among the best settings on the build years (1.06-1.27 on QQQ
and SPY+QQQ) to the worst on 2026 (0.40-0.53). That is what a lucky setting looks like.

## 3. Shares 2006-2016 (never used above), 0.02% a round trip: PF of the live rule (30 / 3)

| SPY | QQQ | IWM | DIA |
| --- | --- | --- | --- |
| 336 trades, +0.18%, PF 1.26 | 343, +0.25%, 1.31 | 350, +0.16%, 1.16 | 331, +0.11%, 1.16 |

All 36 share cells are profitable (PF 1.13-1.49) on all four tickers. The dip signal itself works on IWM and DIA too;
what failed there in 2024-25 is the option trade (DIA: 27 of 88 signals had no tradable pair or broke the $450 cap).

## Verdict: FAIL
- The pick (QQQ alone) passes the unseen check (PF 1.63 at doubled cost, 24 trades) but fails the nearby check (3 of 8).
- The proposal (SPY+QQQ) is barely profitable on the build years at doubled cost (1.01) and 1 of 8 neighbors is profitable.
- Shares say there is no lasting ticker effect to exploit.
- No rule change for C to approve: D's dip keeps SPY, QQQ, IWM, DIA. D's own learning rule (bench a part after 15+
  trades with PF < 0.9) stays the judge of the dip part live (0 of 3 so far, -$217).
- Seen after the fact (not a candidate): every set did well in 2026 and badly in 2024-25 at doubled cost; D's dip as a
  whole is still under the bar (all years doubled 0.91, as on Dec 5).
