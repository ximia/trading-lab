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
| `lab/structure.py` | Trend, levels and candlestick table for E's evening research (`python -m lab.structure bars/*.csv`) |
| `lab/optreal.py` | RSI-2 put spreads priced with real Alpaca option bars (`data/options/`), results/2026-12-04-real-option-prices.md |
| `lab/trader.py` | GitHub Actions daily close check for A, B, C (on/off switch: `trader-mode.txt`) |
| `lab/checks.py` | Self-checks after every trader run; problems go to `notes/ALERTS.md` + phone |
| `lab/morning.py` | Morning numbers pushed to the phone (levels, RSI-2 trigger prices, open spreads) |
| `lab/refresh.py` | Nightly re-download of `data/` for research |
| `lab/broker.py`, `lab/positions.py`, `lab/ledger.py`, `lab/config.py`, `lab/notify.py` | Alpaca paper client, per-strategy spread book, ledger rows, strategy settings, phone alerts |
| `.github/workflows/` | The scheduled scripts (see "Automation" below) and the offline tests |
| `tests/` | Offline tests with a simulated Alpaca account (`python -m pytest -q`) |
| `runs/` | One report per trader run (`YYYY-MM-DD-trader.md`) |
| `data/` | Price snapshots (daily from Dec 22 2016 (VIX Dec 5), kept by the nightly refresh since Dec 30: SPY, QQQ, IWM, DIA, VIX; note a hole Dec 5-21 2016 after the `data/old/` files (DIA Dec 9-21); SPY and QQQ hourly 2y; SPY 15-min 60d; `data/old/`: SPY, QQQ, IWM, DIA, VIX daily 2006-2016 and 1993-2005 for out-of-period checks) |
| `lab/weekly_robust.py` | Weekly review robustness checks (doubled costs, other tickers, 2007-2016) |
| `lab/weekly_dec12.py` | Weekly review Dec 12 checks: C2 on 5 new sector ETFs, C2/C at $0.09 a leg, CW neighbors ($7/$8/0.40 delta), #8 overnight on 10 sector ETFs |
| `lab/weekly_dec19.py` | Weekly review Dec 19 checks: C2 priced at the last trade by 3:30 PM ET (30-min option bars), C2/C/CW overlap and combined drawdown, CW's 6 missing deep puts priced (neighbor strikes, else a Black-Scholes skew model) |
| `lab/strike_guard.py` | BACKLOG #25 thin-strike guard study (failed): nearest tradable strike within $1-3 vs skipping, real option bars (`data/options/guard_put_bars.csv`) |
| `lab/e_shape.py` | BACKLOG #22 study: which debit-spread shape E should buy with its $400-500 cap (long delta 0.60 live vs 0.55-0.40), real option trades turned into one volatility curve a day (`data/options/shape_curves.csv.gz`) |
| `lab/futures.py` | BACKLOG #12 study: the winners as micro futures (MES, MNQ, M2K, MYM), prop-legal 6 PM to 4 PM sessions vs multi-day, and a LucidFlex 25K evaluation replay (`data/futures/`: ES, NQ, RTY, YM daily bars from Yahoo, not refreshed nightly) |
| `lab/orb_vwap.py` | BACKLOG #9 study (failed): SPY/QQQ opening range breakout with VWAP and volume filters on 5-minute bars 2016-2026 (run by `research-orb.yml`) |
| `lab/d_dip_tickers.py` | BACKLOG #13 study (failed): D's dip spreads on fewer tickers (15 sets picked on 2024-25, checked on 2026, nearby RSI/hold settings, shares 2006-16), real option bars (`data/options/ddip_put_bars.csv`) |
| `lab/c_late.py` | BACKLOG #26 study (pass on timing): C's 81 trades and CW's $10 twin priced at the last trade by 3:30 / 3:00 PM ET (30-min option bars, `data/options/c_late_put_bars30.csv`) vs the close, 5 cost levels incl. the live $32 a round trip |
| `lab/downtrend.py` | BACKLOG #27 study (pass, shares): RSI(2) and IBS dips in shares when the index is under its 200-day, built 2006-16, checked 2017-26, doubled cost, 18 versions |
| `lab/e_triggers.py` | BACKLOG #30 study (weak): E's watch triggers (50-day / 20-day / 200-day crosses) traded with E's live spread and exits, 2006-2026 (VIX-priced) + real 2024-26 option curves |
| `lab/crash_guard.py` | BACKLOG #31 study (IBS guard pass, RSI guard weak): crash guards (depth under the 200-day, losing-streak pause, stop) for the downtrend share dips, 1993-2016 build / 2017-26 unseen, D's $ book ($2,500, 2 open) |
| `lab/tom_shares.py` | BACKLOG #32 study (weak signal, fails as a D part): turn of the month in shares, 20 timings, picked on 2006-26, checked on 1993-2005, random-day luck check, D's $ book next to the IBS part |
| `lab/ibs_more.py` | BACKLOG #33 study (fail): D's IBS book on more tickers (index ETFs + 3 or 9 SPDR sectors) and 2-4 slots, build 2017-21 / unseen 2022-26, random same-day order check, 1993-2016 sizing check |
| `lab/oil_guard.py` | BACKLOG #35 study (fail): skip D's IBS entries after a WTI oil spike (N 5/10/20 days x X 5/10/15%), build Oct 2000-2016 / unseen 2017-26, D's $ book; WTI daily from Yahoo CL=F in `data/futures/cl_daily.csv` (Aug 2000 - Dec 2026, not refreshed nightly) |
| `lab/weekly_dec26.py` | Weekly review Dec 26 checks: C2's rules on 6 new ETFs (SMH, XBI, KRE, XOP, IYR, XRT; real option bars `data/options/weekly_1226_put_bars.csv`), #27 downtrend dips and #30 E triggers on 1993-2005 (`data/old/*_1993_2005.csv`), #26 C/CW at 3:30 PM without their best trades + bootstrap |
| `results/` | Study outputs and write-ups, one file per research round |
| `ledger/trades.csv` | Every paper trade: Alpaca paper fills, Webull paper trades, rule-only forward test |
| `notes/` | HANDOFF (status + next step), JOURNAL, BACKLOG, AUDIT_LOG, ALERTS (script self-check problems) |
| `CLAUDE.md` | Rules and reading order for any Claude session in this repo |

## Paper strategies (from Dec 4, 2026)
Alpaca's paper account holds $100,000 and can't be changed, so each strategy is sized and scored against its
own virtual bankroll. The spread strategies trade RSI(2) dip signals with bull put credit spreads (sell ~0.30-delta put,
buy W dollars lower, 10-18 days to expiration, 1 contract).

| | Strategy | Signals | Tickers | Bankroll | Spread width | Tags | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | Small (RETIRED Dec 5) | classic | SPY, QQQ | $2,000 | $1 (+ $1 call debit spread) | `rsi2ps`, `rsi2cs` | Opens nothing new. $1 spreads lose after costs; C trades the same signal |
| C2 | Big 2 (from Dec 7) | classic (C's exact rules) | DIA, XLK, XLV, XLI | $5,000 | $5 | `c2ps` | $450 per spread, 1 per ticker (4 open). Take profit: closes once the spread can be bought back for half the credit or less. Weak pass: results/2026-12-05-c2-more-symbols.md |
| CW | Big Wide (from Dec 7) | classic (C's exact rules) | SPY, QQQ, IWM | $10,000 | $10 (same short put as C) | `cwps` | $950 per spread, 3 open. Research night #16: results/2026-12-05-research-night.md |
| B | Loose | loose | SPY, QQQ | $5,000 | $5 | `lps` | $450 per spread, 3 open |
| C | Big | classic | SPY, QQQ, IWM | $5,000 | $5 | `bps` | $450 per spread, 3 open |
| E | Research (from Dec 7) | Claude's evening research (news, trend, levels, candles) | SPY, QQQ, IWM, AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA | $5,000 | call/put debit spreads 30-60 days out | `res` | $500 per trade, 3 open, $1,500 open risk; exits +50% / -50% / 10 days left / invalidation |
| D | Wild (experiment, from Dec 7) | wild dip + intraday breakout + IBS dip (shares) | SPY, QQQ, IWM, DIA (+ shares) | $5,000 | $5 | `wdip`, `wbo`, `wibs` | $450 per spread, 4 open, $2,000 open risk; breakout ~$150 risk; IBS ~$2,500 of shares a trade, 2 open |

Signals (`python -m lab.rsi2 state --version classic|loose`):
- classic: enter near the close when RSI(2) < 10 and the close is above its 200-day average; exit at the close
  on the first day the close is above its 5-day average, or after 10 trading days. About 8-12 signals a year per ticker.
- loose: enter near the close when RSI(2) < 25 (no trend filter); exit at the close 3 trading days later.
  About 25 signals a year per ticker.
- wild (D's dip part): like loose but RSI(2) < 30, on SPY, QQQ, IWM, DIA. D also trades the SPY first-hour
  breakout in shares every day it fires (lab/wild.py, checked every 15 minutes), learns from its own results
  (lab/wild_learn.py: benches a losing part, daily loss stop, account floor). See results/2026-12-04-wild-d.md.
- IBS dip (D's every-day part, from Dec 7, run by the trader near the close): IBS = (price - day's low) /
  (day's high - day's low). Buy about $2,500 of shares when IBS < 0.2; sell when IBS > 0.8 or after 5 trading
  days; at most 2 open. SPY, QQQ, IWM, DIA. Waits on SPY while a breakout trade is open there, and the breakout
  skips SHORT trades while IBS holds SPY (Alpaca rejects orders that cross). Research night #5.

Why $5 spreads for B and C: trading costs are charged per contract, so on $1 spreads they eat most of the edge
(see results/2026-12-04-sizing.md). A stays at $1 as the small, low-risk baseline.

Not automated yet: `orb` first-hour breakout (SPY shares, bracket order).

## Automation (GitHub Actions, no AI)
Scripts do the fast, mechanical work; Claude does the thinking (research, review, fixes).
Keys live only in repo secrets: `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` (paper), optional `NTFY_TOPIC` (phone alerts).

| Workflow | When (Pacific) | Does |
| --- | --- | --- |
| Trader (daily close check) | ~12:20-12:40 PM trading days | Same rules as the Claude close check. Live prices and quotes from Alpaca at that moment. LIVE paper trading since Dec 4; switch in `trader-mode.txt` (`live` / `dry-run`) |
| Self-checks | after every trader run (also on demand) | Trades vs rules, positions vs orders, risk limits, leftover orders, ledger vs fills |
| D Wild (intraday breakout) | every 15 min while open | SPY first-hour breakout for strategy D: enter, manage, close before the bell |
| E Research (place and manage) | ~7:10 AM and ~12:10 PM trading days | Places the trades Claude planned in `plans/E.json`; checks E's exits |
| Morning numbers | ~5:20 AM trading days | Levels, VIX, RSI(2) trigger prices, open spreads and exit prices, last trader run |
| Refresh research data | ~2:05 PM trading days | Re-downloads `data/` (research only) |
| Clock (outside timer) | every 5 min, 5:00 AM-3:55 PM weekdays | Started by cron-job.org because GitHub's own timer rarely fires here. `lab/clock.py` reads the cron lines above and starts whatever is due (skips anything already started for that slot) |
| Research - scalper backtest | by hand (or when `lab/scalper.py` changes) | BACKLOG #24 study on 1-minute QQQ + option bars; read-only data, commits only `results/2026-12-10-scalper*` (temporary) |
| Research - 0DTE condor backtest | by hand (or when `lab/condor.py` changes) | BACKLOG #10 study on 1-minute SPY/QQQ + 0DTE option bars; read-only data, commits only `results/` (temporary) |
| Research - thin-strike guard | by hand (or when `lab/strike_guard.py` changes) | BACKLOG #25 study: fetches daily option bars for neighbor strikes (read-only data), commits `data/options/guard_put_bars.csv` and `results/2026-12-14-strike-guard*` (temporary) |
| Research - E spread shape | by hand (or when the workflow file changes) | BACKLOG #22 study: reads option and stock bars (read-only data), commits `data/options/shape_curves.csv.gz` and `results/2026-12-15-e-shape*` (temporary) |
| Research - opening range breakout | by hand (or when `lab/orb_vwap.py` changes) | BACKLOG #9 study on 5-minute SPY/QQQ bars; read-only data, commits only `results/2026-12-17-orb-vwap*` (temporary) |
| Check connection | on demand | Confirms the keys reach a PAPER account; tests data and phone alerts |
| Tests | every push | Offline tests with a simulated Alpaca account |

Safety: the trading URL is hard-coded to Alpaca paper, every run confirms a paper account ("PA..." account
number) before anything else, and the trader never uses close_position (it closes each strategy's exact legs).

## Quick commands
```
python -m lab.rsi2 state --csv data/spy_daily.csv --price 735.20 --start 2026-12-07
python -m lab.rsi2 strike --price 735.2 --vix 18.5 --dte 14 --delta 0.30 --kind put
python -m lab.orb state --csv today_spy_1h.csv --now "2026-12-07 10:31"
python -m lab.data saved_fetch_output.txt data/new.csv
python -m lab.strategies          # re-run the round-1 study
python -m pytest -q               # offline tests (simulated Alpaca)
python -m lab.trader --mode dry-run --force   # needs ALPACA_* env vars: plan today's trades, place nothing
```
Cloud sessions have no internet in the shell: fetch Yahoo chart URLs with the Apify `apify--web-fetch` tool
(see `lab/data.py`), then convert the saved output with `python -m lab.data`.
