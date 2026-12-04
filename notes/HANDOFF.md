# Handoff: where the lab stands and what's next

Last updated: 2026-12-04 (end of the setup chat). Update this file whenever the plan changes.

## Where things stand
- Paper trading is live (Alpaca paper account, options level 3) with three strategies, each on its own virtual bankroll:
  A Small (classic RSI-2, SPY/QQQ, $1 spreads, $2,000), B Loose (loose RSI-2, SPY/QQQ, $5 put spreads, $5,000),
  C Big (classic RSI-2, SPY/QQQ/IWM, $5 put spreads, $5,000). Details: README.md.
- Today SPY is below its 200-day average, so A and C wait; B can trade.
- Claude scheduled tasks (Pacific time) currently do all the work:

| Task | ID | When | Status |
| --- | --- | --- | --- |
| Morning market brief | trig_01KEEHN4n1bnjjgtkRfTyggD | 5:47 AM weekdays | on |
| Close check (3 strategies) | trig_01XYFtkDDS6CXaSrC6rehJer | 12:38 PM weekdays | on |
| Auditor | trig_01Ec7Ev4rU9Y5v7QGBixj3wS | 1:47 PM weekdays | on |
| Evening research | trig_01GVkASJZd4TG2yXYCwLLgnn | 4:43 PM weekdays | on |
| Weekly review | trig_01WfFGzwa4K9s4SHjSGWFP1S | Sat 10:13 AM | on |
| (old close check) | trig_01SBboVgvWvLdd5r9n4GYtjd | | paused, can delete |
| (old weekly) | trig_01QDpie29YoTJbxpXumyFn9J | | paused, can delete |

## Decided next step (C agreed on Dec 4): hybrid "scripts + AI"
Move everything that doesn't need AI onto free GitHub Actions scripts in this repo; keep Claude for judgment.

Scripts (no AI, GitHub Actions, paper keys in repo secrets):
1. `lab/trader.py` + `.github/workflows/trade.yml`: the daily close check, same rules as the Claude close-check
   task prompt (strategies A/B/C, tags, risk limits, fill stepping mid -> halfway -> natural, exact-quantity
   multi-leg closes, never close_position, ledger rows via csv module). Use `alpaca-py` with secrets
   ALPACA_API_KEY / ALPACA_SECRET_KEY (paper endpoint only; refuse to run if the account isn't paper).
   GitHub cron is UTC only: market close is 21:00 UTC in winter and 20:00 UTC in summer, so schedule both
   and let the script check the Alpaca clock (run when about 20-25 minutes before the close).
2. Self-checks after every run (`lab/checks.py`): each trade vs the rules, ledger vs Alpaca fills, risk limits,
   leftover orders. Problems go to `notes/ALERTS.md` and a push to C's phone via ntfy (secret NTFY_TOPIC).
3. Nightly data refresh workflow (daily + hourly bars into data/).
4. Morning numbers (levels, open positions, RSI-2 trigger prices) pushed via ntfy.
5. Run the script in dry-run mode alongside the Claude close check for 3-5 trading days; compare; then
   pause the Claude close check.

AI after cutover:
- Daily watchdog (replaces the auditor): reads notes/ALERTS.md; if clean, stops right away; if not, investigates and fixes.
- Research 3 evenings a week (Mon/Wed/Fri).
- Weekly review: also reviews the scripts' code and results; proposes improvements.
- Morning brief: keep the AI news part, or drop it once the scripted numbers work (C to decide).

Design principle C confirmed (Dec 4): scripts do anything fast or mechanical (live prices, orders, rule checks);
AI does anything that needs thinking (news, research, judgment, fixes, reviews).
- The trading script must pull LIVE prices and option quotes from Alpaca at the moment it trades. The nightly
  refresh is only for the research history files in data/.
- RSI-2 strategies decide once a day near the close, so one run a day is enough for them.
- Future day-trade strategies (e.g. first-hour breakout) need minute-level watching: GitHub Actions can run about
  every 5 minutes; second-by-second needs a small always-on server (~$5/month). Add that only once a day-trade
  strategy passes testing.
- C mostly uses his phone and works 1:30 PM swing shift: everything must run unattended; alerts go to his phone.

Rule for AI changes: bugs, broken data and failing code -> fix automatically, test, log in AUDIT_LOG.
Strategy rules (entries, exits, sizing, new strategies) -> propose with evidence; C approves in chat.

## Status of C's setup steps
- 2026-12-04 11:07 PT: C says the Alpaca paper API keys are added as repo secrets. Not yet verified (this session's
  GitHub access can't read Actions settings). First build step: a small workflow that connects with the keys and
  confirms the account is a paper account, then reports success or the exact error.

## What C needs to do (from his phone)
1. Alpaca paper dashboard -> create API keys (paper).
2. GitHub -> ximia/trading-lab -> Settings -> Secrets and variables -> Actions -> add ALPACA_API_KEY and ALPACA_SECRET_KEY.
   Claude never sees or handles the keys.
3. Optional: install the ntfy app, pick a private topic name, add it as secret NTFY_TOPIC.
