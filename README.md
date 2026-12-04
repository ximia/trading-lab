# Trading Lab

Strategy research, backtests and the paper-trading ledger for C's trading lab.
Plan doc: https://claude.ai/artifact/C1nMtpzv1eR3AVw29E8uha

**Ground rules**
- Paper trading only until a strategy clears the pipeline (see the plan doc).
- Claude researches, tests, flags signals and places PAPER trades. Real-money trades are placed by C (or C's own program), never by Claude.
- Judge strategies by profit factor, average trade and worst drawdown, not win rate.

## Layout
| Path | What |
| --- | --- |
| `lab/data.py` | Load Yahoo Finance chart data (from the Apify web-fetch tool) into CSV |
| `lab/strategies.py` | Strategy library + the round-1 study (`python -m lab.strategies`) |
| `lab/rsi2.py` | RSI(2) live signal state, forward-test path, option strike picker |
| `lab/orb.py` | First-hour breakout live state for today |
| `data/` | Price snapshots (daily 10y: SPY, QQQ, IWM, DIA, VIX; SPY hourly 2y; SPY 15-min 60d) |
| `results/` | Study outputs and write-ups, one file per research round |
| `ledger/trades.csv` | Every paper trade: Alpaca paper fills, Webull paper trades, rule-only forward test |
| `notes/` | JOURNAL (what each run found), BACKLOG (ideas + status), AUDIT_LOG (problems found) |
| `CLAUDE.md` | Rules and reading order for any Claude session in this repo |

## Paper strategies (from Dec 4, 2026)
Alpaca's paper account holds $100,000 and can't be changed, so each strategy is sized and scored against its
own virtual bankroll. All three trade RSI(2) dip signals with bull put credit spreads (sell ~0.30-delta put,
buy W dollars lower, 10-18 days to expiration, 1 contract).

| | Strategy | Signals | Tickers | Bankroll | Spread width | Tags | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | Small | classic | SPY, QQQ | $2,000 | $1 (+ $1 call debit spread) | `rsi2ps`, `rsi2cs` | $100 per spread, $300 open |
| B | Loose | loose | SPY, QQQ | $5,000 | $5 | `lps` | $450 per spread, 3 open |
| C | Big | classic | SPY, QQQ, IWM | $5,000 | $5 | `bps` | $450 per spread, 3 open |

Signals (`python -m lab.rsi2 state --version classic|loose`):
- classic: enter near the close when RSI(2) < 10 and the close is above its 200-day average; exit at the close
  on the first day the close is above its 5-day average, or after 10 trading days. About 8-12 signals a year per ticker.
- loose: enter near the close when RSI(2) < 25 (no trend filter); exit at the close 3 trading days later.
  About 25 signals a year per ticker.

Why $5 spreads for B and C: trading costs are charged per contract, so on $1 spreads they eat most of the edge
(see results/2026-12-04-sizing.md). A stays at $1 as the small, low-risk baseline.

Not automated yet: `orb` first-hour breakout (SPY shares, bracket order).

## Quick commands
```
python -m lab.rsi2 state --csv data/spy_daily.csv --price 735.20 --start 2026-12-07
python -m lab.rsi2 strike --price 735.2 --vix 18.5 --dte 14 --delta 0.30 --kind put
python -m lab.orb state --csv today_spy_1h.csv --now "2026-12-07 10:31"
python -m lab.data saved_fetch_output.txt data/new.csv
python -m lab.strategies          # re-run the round-1 study
```
Cloud sessions have no internet in the shell: fetch Yahoo chart URLs with the Apify `apify--web-fetch` tool
(see `lab/data.py`), then convert the saved output with `python -m lab.data`.
