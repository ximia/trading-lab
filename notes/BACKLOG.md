# Strategy backlog

Status: `todo`, `testing`, `pass`, `weak`, `fail`, `live` (paper); the weekly review adds `confirmed` or `rejected`
after its own robustness check. Keep one line per idea; link results files. Priority 1 is tested first.
Re-ordered by the weekly review of Dec 5: costs decide almost everything, so measuring real fills comes first.
C Big stays exactly as it is (C's decision, Dec 5): it is the one strategy that passed every test. Improvements are tested as "C clones" (#15 more symbols first, then #16, #2, #18); a clone that passes runs on paper next to C (C2, C3...), C approves.

| # | Idea | Type | Priority | Status | Result |
| --- | --- | --- | --- | --- | --- |
| 14 | Track fill cost per live trade (mid at order time vs fill) and compare with break-even ($0.07/leg B, $0.135 C) | Monitoring | 1 | testing | Weekly review reads it from Alpaca order history (first limit = mid at order time, no code change). Dec 4: B entries $27 (SPY) and $28 (QQQ) below mid = ~$0.14/leg on the entry alone; real trades nearby suggest ~$10/$3. results/2026-12-05-weekly-review.md |
| 1 | Re-test RSI-2 put spreads with real historical option prices (Alpaca option bars, Feb 2024+): A, B, C and D's dip (incl. DIA, less liquid options) | Validation | 1 | testing | Round 1 (Dec 4): C pass (PF 2.39), B weak (1.35), A weak, D dip fail (1.09). results/2026-12-04-real-option-prices.md. Weekly review Dec 5: C confirmed, B and A rejected (results/2026-12-05-weekly-review.md). Round 2: prices ~30 min before the close (30-min bars), deltas 0.25/0.35 for C |
| 15 | C clone "more symbols": C's exact rules on DIA, XLK, XLF, XLE, XLV, XLI, AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA, real option prices | Validation | 1 | weak pass (4 ETFs), live (C2, paper from Dec 7) | Dec 5 chat (results/2026-12-05-c2-more-symbols.md): all 13 fail (doubled-cost PF 1.07); stocks fail (1.00); DIA+XLK+XLV+XLI weak pass: PF 1.88 real, 1.50 doubled, 2024-25 2.40, 2026 1.15, ~28 trades/yr, all four passed the 2016-21 share check. XLE fails both tests, XLF does not fit $5 spreads. Candidate "C2" (C decides; weekly review re-checks) |
| 16 | C clone "wide" + B bigger: classic (C) and loose (B) signals with $10-wide and ~0.40-delta short put spreads instead of $5 / 0.30. More credit per leg, so per-leg costs eat less. Real option prices, doubled costs, build on 2024, check on 2025-26 | Options structure | 1 | todo | C (Dec 5): keep C as is, test changes as clones; fine with more risk per trade if it works. More contracts alone would not help (costs grow with them). A passing clone runs on paper next to C as "C2" (C approves) |
| 19 | C's rules on single stocks with an earnings filter (skip a trade if earnings fall inside the 2-week hold) | Validation | 2 | todo | From #15: the dip signal worked on stock shares 2016-21 (PF 1.5-7.8) but the put spreads did not (PF 1.00 at doubled costs). Needs past earnings dates |
| 2 | C clone "exits": RSI-2 put-spread exits: take profit at 50% of credit, stop at 2x credit | Options management | 1 | todo | Test on C first (the confirmed one), real prices, doubled costs |
| 18 | C clone "patient orders": first limit a few cents better than mid, longer waits, start ~35-40 min before the close. Fills can't be backtested from bars: measure on live paper trades of a clone (B trades most often) | Execution | 1 | todo | Dec 4 entries gave up $27-28 vs mid; B's break-even is ~$14/spread. Needs C's OK before any live strategy's fill steps change |
| 17 | Everyday strategy for D (C wants one that trades most days): improve D the right way, not by tuning until it looks good. Candidates: #9 first-hour breakout + VWAP/volume filters, #10 0DTE iron condors on calm days, #5 IBS, #13 D dip on SPY+QQQ only. Build on older data only, check on unseen data, doubled costs, count versions | Day / swing | 1 | todo | C (Dec 5 chat). D keeps running Monday as a paper experiment meanwhile (fills and daily data) |
| 13 | PROPOSAL (C decides): D dip on SPY+QQQ only, drop IWM and DIA | Rule change | 2 | todo | Real prices: SPY+QQQ PF 1.32, IWM+DIA PF 0.90 (results/2026-12-04-real-option-prices.md). Weekly review: at doubled costs SPY+QQQ PF 1.07, older period 1.01: helps but does not clear 1.1 |
| 5 | IBS dip buy (close near the day's low) | Swing 1-3 days | 2 | todo | |
| 6 | VIX spike buy (VIX far above its 10-day average) | Swing | 2 | todo | |
| 7 | Turn of the month and pre-holiday | Swing 1-4 days | 2 | todo | |
| 8 | Overnight hold (buy the close, sell the open) | Overnight | 3 | todo | |
| 9 | Opening range breakout with VWAP and volume filters (5/15/30 min) | Day trade | 3 | todo | Plain first-hour breakout rejected Dec 5 (see below) |
| 10 | 0DTE iron condors on calm days | Options day trade | 3 | todo | |
| 11 | Fed and CPI day patterns | Event | 3 | todo | |
| 12 | MES futures versions of the winners (for C's prop account) | Futures | 3 | todo | |
| 3 | Bear version for downtrends: RSI-2 > 90 below the 200-day avg -> bear call spread | Swing | - | fail | results/2026-12-04-wild-d.md (0 of 12 versions profitable on 2024-2026, few trades) |
| - | RSI-2 classic, $5 put spreads (C Big) | Swing | - | live (C), confirmed | Real prices PF 2.39; doubled costs PF 1.93; signal on unseen 2007-2016 PF 1.58-1.72 on SPY, QQQ, IWM. results/2026-12-05-weekly-review.md |
| - | RSI-2 classic, $1 spreads (A Small) | Swing | - | retired Dec 5 (C), rejected | Doubled costs PF 0.84, older period 0.54: the $1 size can't carry the costs (signal itself is fine, C trades it). results/2026-12-05-weekly-review.md |
| - | RSI-2 loose, $5 put spreads (B Loose) | Swing | - | live (B, probation; bigger version #16), rejected | Doubled costs PF 1.09 (< 1.1); same rules on IWM PF 0.97, DIA 0.73. results/2026-12-05-weekly-review.md |
| - | D Wild: RSI-2 < 30 dip (4 tickers) + SPY first-hour breakout, self-benching | Combo | - | live (D, paper experiment from Dec 7; C wants it improved into an everyday strategy, #17) | results/2026-12-04-wild-d.md. Dip: fail (real prices 1.09; 0.88 at doubled costs). Breakout: rejected Dec 5 |
| - | First-hour breakout | Day trade | - | rejected | Round 1 weak pass (SPY unseen PF 1.13). Dec 5: SPY unseen at doubled cost 1.06, QQQ unseen 1.06. results/2026-12-05-weekly-review.md |
| - | Prior-day high/low retest (EllyDTrades video) | Day trade | - | fail | results/2026-12-04-round1.md |
| - | Gap fade/follow, trend filter, first-hour follow, intraday momentum | Day trade | - | fail | results/2026-12-04-round1.md |
