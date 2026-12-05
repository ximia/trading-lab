# Strategy backlog

Status: `todo`, `testing`, `pass`, `weak`, `fail`, `live` (paper). Keep one line per idea; link results files.
Priority 1 is tested first.

| # | Idea | Type | Priority | Status | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | Re-test RSI-2 put spreads with real historical option prices (Alpaca option bars, Feb 2024+): A, B, C and D's dip (incl. DIA, less liquid options) | Validation | 1 | testing | Round 1 (Dec 4): C pass (PF 2.39), B weak (1.35, loses at paper costs), A weak, D dip fail (1.09; IWM+DIA lose). results/2026-12-04-real-option-prices.md. Round 2: prices ~30 min before the close (30-min bars), deltas 0.25/0.35 |
| 2 | RSI-2 put-spread exits: take profit at 50% of credit, stop at 2x credit | Options management | 1 | todo | |
| 3 | Bear version for downtrends: RSI-2 > 90 below the 200-day avg -> bear call spread | Swing | 1 | fail | results/2026-12-04-wild-d.md (0 of 12 versions profitable on 2024-2026, few trades) |
| 4 | RSI-2 on sector ETFs (XLK, XLF, XLE, XLV, XLI) and mega caps | Swing | 2 | todo | |
| 5 | IBS dip buy (close near the day's low) | Swing 1-3 days | 2 | todo | |
| 6 | VIX spike buy (VIX far above its 10-day average) | Swing | 2 | todo | |
| 7 | Turn of the month and pre-holiday | Swing 1-4 days | 2 | todo | |
| 8 | Overnight hold (buy the close, sell the open) | Overnight | 3 | todo | |
| 9 | Opening range breakout with VWAP and volume filters (5/15/30 min) | Day trade | 3 | todo | |
| 10 | 0DTE iron condors on calm days | Options day trade | 3 | todo | |
| 11 | Fed and CPI day patterns | Event | 3 | todo | |
| 12 | MES futures versions of the winners (for C's prop account) | Futures | 3 | todo | |
| 13 | PROPOSAL (C decides): D dip on SPY+QQQ only, drop IWM and DIA | Rule change | 1 | todo | Real prices: SPY+QQQ PF 1.32, IWM+DIA PF 0.90 (results/2026-12-04-real-option-prices.md) |
| 14 | Track fill cost per live trade (mid at order time vs fill) and compare with break-even ($0.07/leg B, $0.135 C) | Monitoring | 1 | todo | B only works with tight fills |
| - | RSI-2 classic | Swing | - | live (A, C) | results/2026-12-04-round1.md |
| - | RSI-2 loose | Swing | - | live (B) | results/2026-12-04-sizing.md |
| - | D Wild: RSI-2 < 30 dip (4 tickers) + SPY first-hour breakout, self-benching | Combo | - | live (D, paper experiment from Dec 7) | results/2026-12-04-wild-d.md |
| - | First-hour breakout | Day trade | - | weak | results/2026-12-04-round1.md |
| - | Prior-day high/low retest (EllyDTrades video) | Day trade | - | fail | results/2026-12-04-round1.md |
| - | Gap fade/follow, trend filter, first-hour follow, intraday momentum | Day trade | - | fail | results/2026-12-04-round1.md |
