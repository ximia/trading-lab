# Audit log (newest first)

Format: date | severity (high/medium/low) | what was wrong | evidence | status (open/fixed) | fix.

2026-12-04 | medium | No scheduled (cron) GitHub Actions run has fired yet. Missed: trader 12:20 and 12:38 PT, E executor 12:10 PT, D Wild 12:00-12:55 PT (6 slots); today's trader run was started by hand | `gh api actions/runs?created=2026-12-04`: 9 runs, all push or workflow_dispatch, 0 schedule; all 8 workflows "active" on default branch main | open | Nothing to fix in code (GitHub's scheduler can be slow to pick up new workflows). Monday: the 5:20 AM PT morning numbers is the first cron; if it doesn't run, D and E have no backup. Keep the Claude close check ON until a scheduled trader run is seen (C decides)
2026-12-04 | low | D study (results/2026-12-04-wild-d.md) priced costs as 0.01% of the share move, but D's dip part trades $5 put credit spreads (incl. DIA, less liquid options); "unseen" 2024-2026 was already used by round 1 (222 versions) to pick the RSI-2 dip | results/wild_d_parts.csv; lab/wild_study.py COST; sizing study says spread costs are per contract | open | Auditor re-check on never-used 2007-2016: RSI<30 dip still profitable (SPY PF 1.24, IWM PF 1.18) but SPY 2010-2016 flat (PF 0.99). Added to results file; BACKLOG #1 (real option prices) now covers D's tickers
2026-12-04 | low | Ledger P/L is before Alpaca's pass-through fees | cash $100,168.80 vs $100,169.00 from today's 8 option fills (-$0.20); fee activities post the next day | open | Too small to change rows; weekly review: reconcile fees per strategy
2026-12-04 | ok | Trade audit A/B/C: signals at the 1:00 PM close match the trader (B Loose SPY RSI(2) 13.13, QQQ 22.76; A/C none). Strikes, 14 days, $5 width, risk $410/$399, tags, 2 of 3 open, no hanging orders, positions = B's 4 legs, ledger = fills | Alpaca orders/fills/positions, Yahoo closes | - | -

2026-12-04 | low | trader report "Max risk" showed risk at the limit price, not the fill ($422/$406 vs $410/$399) | runs/2026-12-04-trader.md vs ledger | fixed | report uses the fill price (ledger was already right)

2026-12-04 | high | rsi2 state flags never fired for same-day entries/exits | replay of 380 days | fixed | entry/exit flags read from the rule path
2026-12-04 | medium | replace_order_by_id drops the strategy tag | test order | fixed | jobs pass client_order_id + "-r1"
2026-12-04 | medium | paper fills at mid never happen | test trade | fixed | close check steps price toward natural
