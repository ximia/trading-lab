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

## Paper sizing: a virtual $2,000 account
Alpaca's paper account holds $100,000 and can't be changed, so the lab sizes and scores everything as if the
account were $2,000: every spread is $1 wide (1 contract), max risk $100 per spread, at most $300 of open
risk at once. Results are reported in dollars and as % of $2,000.

## Strategies in paper trading (from Dec 7, 2026)
| Tag | Strategy | How it trades |
| --- | --- | --- |
| `rsi2ps` | RSI(2) dip buy | Bull put credit spread on SPY/QQQ: sell ~0.30-delta put, buy $1 lower, 10-18 days out |
| `rsi2cs` | RSI(2) dip buy | Bull call debit spread on SPY/QQQ: buy ~0.50-delta call, sell $1 higher, 10-18 days out |
| `orb` | First-hour breakout | SPY shares, bracket order: stop at range middle, target 2x risk, flat by the close (not automated yet) |

RSI(2) rules: enter near the close when RSI(2) < 10 and the close is above its 200-day average; exit at the
close on the first day the close is above its 5-day average, or after 10 trading days.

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
