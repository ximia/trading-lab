# Trading Lab: instructions for any Claude session working in this repo

This repo is C's (Colby's) trading lab: research, backtests, paper-trading ledger and lab notes.
C is a 19-year-old beginner learning options. He reads on his phone and likes raw numbers in simple tables.
Plan doc: https://claude.ai/artifact/C1nMtpzv1eR3AVw29E8uha

## Hard rules
- PAPER TRADING ONLY. Orders go only through the Alpaca Paper Trading connector, after confirming the account is paper.
  Claude never places real-money trades, moves money, or changes account settings. Real money is C's decision and action.
- Never make up prices or results. Every number comes from data in this repo, Alpaca, or a fetched source.
- Research discipline: tune only on older data, check on newer data the rule never saw, include trading costs,
  report how many versions were tried. A rule passes only if profitable on unseen data with profit factor > 1.1
  AND most nearby settings are profitable too. More tests means more chances of a lucky fake winner.
- Judge strategies by profit factor, average trade after costs and worst drawdown, not win rate.

## Read first, every session
0. `notes/HANDOFF.md`: where things stand and the agreed next step.
1. `README.md`: the live paper strategies (A Small, B Loose, C Big), bankrolls, tags, commands.
2. `notes/JOURNAL.md`: dated log of what every run found (newest at top). Add your entry when you finish.
3. `notes/BACKLOG.md`: strategy ideas and their status. Pick from here; add new ideas here.
4. `notes/AUDIT_LOG.md`: problems the auditor found, and whether they are fixed.
5. `notes/ALERTS.md` and `runs/`: problems and daily reports from the GitHub Actions scripts.
6. `ledger/trades.csv`: every paper trade.

## Scheduled jobs (Pacific time)
| Job | When | Does |
| --- | --- | --- |
| Morning brief | 5:47 AM weekdays | Levels, news, events, lab status, lesson |
| Close check | 12:38 PM weekdays | RSI-2 signals; opens/closes paper spreads for A, B, C |
| Auditor | 1:47 PM weekdays | Checks today's trades, ledger and positions against the rules; logs problems |
| Evening research + E plans | 4:43 PM weekdays | Shared market research; writes E's trade plan (plans/E.json); D/E reviews; tests one backlog idea |
| Weekly review | Saturday 10:13 AM | Scoreboard, robustness re-checks of new "passes", proposals to C |

GitHub Actions scripts (no AI, see README "Automation"): trader ~12:20-12:40 PM (places the paper trades since
Dec 4; on/off switch `trader-mode.txt`), D Wild breakout every 15 min (lab/wild.py), self-checks after each trader run,
E executor (lab/research.py) ~7:10 AM and ~12:10 PM, morning numbers ~5:20 AM, data refresh ~2:05 PM.
D's own scoreboard: runs/wild_scoreboard.md. E's lessons: notes/E_LESSONS.md.
Strategy settings live in `lab/config.py`: changing them is a strategy rule change (C approves in chat).
Bugs in the scripts: fix, run `python -m pytest -q`, log in AUDIT_LOG.

## Data
Shell has no internet in cloud sessions. Daily/hourly bars: Yahoo chart JSON via the Apify `apify--web-fetch` tool,
converted with `python -m lab.data`. Alpaca connector also offers stock bars (`get_stock_bars`) and option bars
(`get_option_bars`, history since Feb 2024) for research.
