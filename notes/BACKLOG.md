# Strategy backlog

Status: `todo`, `testing`, `pass`, `weak`, `fail`, `live` (paper); the weekly review adds `confirmed` or `rejected`
after its own robustness check. Keep one line per idea; link results files. Priority 1 is tested first.
Re-ordered by the weekly review of Dec 5: costs decide almost everything, so measuring real fills comes first.

| # | Idea | Type | Priority | Status | Result |
| --- | --- | --- | --- | --- | --- |
| 14 | Track fill cost per live trade (mid at order time vs fill) and compare with break-even ($0.07/leg B, $0.135 C) | Monitoring | 1 | testing | Weekly review reads it from Alpaca order history (first limit = mid at order time, no code change). Dec 4: B entries $27 (SPY) and $28 (QQQ) below mid = ~$0.14/leg on the entry alone; real trades nearby suggest ~$10/$3. results/2026-12-05-weekly-review.md |
| 1 | Re-test RSI-2 put spreads with real historical option prices (Alpaca option bars, Feb 2024+): A, B, C and D's dip (incl. DIA, less liquid options) | Validation | 1 | testing | Round 1 (Dec 4): C pass (PF 2.39), B weak (1.35), A weak, D dip fail (1.09). results/2026-12-04-real-option-prices.md. Weekly review Dec 5: C confirmed, B and A rejected (results/2026-12-05-weekly-review.md). Round 2: prices ~30 min before the close (30-min bars), deltas 0.25/0.35 for C |
| 16 | B Loose, bigger: loose signal with $10-wide (and ~0.40-delta short) put spreads instead of $5. More credit per leg, so per-leg costs eat less of it. Real option prices, doubled costs, 2024 data to build / 2025-26 to check | Options structure | 1 | todo | C (Dec 5 chat): wants B bigger and is fine with more risk per trade "as long as we find a strategy that works". More contracts alone would not help (costs grow with them); a wider spread might. If it passes and the weekly review confirms, propose switching B (C approves the final switch) |
| 17 | Everyday strategy for D (C wants one that trades most days): improve D the right way, not by tuning until it looks good. Candidates: #9 first-hour breakout + VWAP/volume filters, #10 0DTE iron condors on calm days, #5 IBS, #13 D dip on SPY+QQQ only. Build on older data only, check on unseen data, doubled costs, count versions | Day / swing | 1 | todo | C (Dec 5 chat). D keeps running Monday as a paper experiment meanwhile (fills and daily data) |
| 15 | C's classic signal on DIA with real option prices (a 4th ticker for C = more trades, faster verdict) | Validation | 1 | todo | Classic signal held on SPY/QQQ/IWM 2007-2016 (PF 1.58-1.72). DIA options are less liquid: price the spreads first. Needs DIA contract bars beyond D's 3-day windows |
| 2 | RSI-2 put-spread exits: take profit at 50% of credit, stop at 2x credit | Options management | 1 | todo | Test on C first (the confirmed one), real prices, doubled costs |
| 13 | PROPOSAL (C decides): D dip on SPY+QQQ only, drop IWM and DIA | Rule change | 2 | todo | Real prices: SPY+QQQ PF 1.32, IWM+DIA PF 0.90 (results/2026-12-04-real-option-prices.md). Weekly review: at doubled costs SPY+QQQ PF 1.07, older period 1.01: helps but does not clear 1.1 |
| 4 | RSI-2 on sector ETFs (XLK, XLF, XLE, XLV, XLI) and mega caps | Swing | 2 | todo | Classic signal is robust; check option bid/ask on these first (costs) |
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
