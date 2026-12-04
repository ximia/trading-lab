# Trader run 2026-12-04 11:32 PT (DRY RUN)

Paper account confirmed. Minutes to the close at start: 88.
- Forced dry run outside the window (88 min to next close): quotes may be stale.

## Signals (live price)

| Ticker | Price | RSI(2) | 5-day avg | 200-day avg | Classic | Loose |
| --- | --- | --- | --- | --- | --- | --- |
| SPY | 729.76 | 15.08 | 735.96 | 732.43 | no | ENTRY |
| QQQ | 657.75 | 26.35 | 664.87 | 684.35 | no | no |
| IWM | 276.20 | 55.38 | 275.8 | 279.15 | no | - |

## Actions

| Strat | Ticker | What | Detail | Price | Max risk | Result |
| --- | --- | --- | --- | --- | --- | --- |
| B | SPY | open put credit spread | Dec 18 716/711 puts, 14d, short put delta -0.30, RSI(2) 15.08 | mid -1.05 > halfway -0.94 > natural -0.83 | $417 | DRY RUN: would place |

## Virtual accounts

| Strategy | Bankroll | Closed trades | Closed P/L | Value | Open | Open risk |
| --- | --- | --- | --- | --- | --- | --- |
| A Small | $2,000 | 0 | $0.00 | $2,000.00 | 0 | $0 |
| C Big | $5,000 | 0 | $0.00 | $5,000.00 | 0 | $0 |
| B Loose | $5,000 | 0 | $0.00 | $5,000.00 | 0 | $0 |

## Self-checks

All checks passed.
