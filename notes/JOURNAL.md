# Lab journal (newest first)

Each run adds a dated entry: what it did, what it found, what it changed, what the next run should look at.

## 2026-12-04 (evening research, 4:43 PT)
- Market: SPY 728.08 (-1.50%), QQQ 654.41 (-2.64%), IWM 275.80 (-0.33%), VIX 21.67 (+17%). Chips fell on a WSJ
  report that OpenAI revenue runs ~20% under plan and on Nvidia missing its 10-Q deadline (NVDA -7.81% to 138.81);
  Nov payrolls -6,000 vs +90,000 expected, 10-yr 5.02%. SPY 0.9% and QQQ 4.5% under their 200-day averages.
- Next week: Mon quiet (NVDA 10-Q status); Wed FOMC 2 PM ET (25 bp hike priced) + AVGO/ADBE earnings; Thu CPI;
  Fri shutdown deadline. B Loose's 3-day exit lands Wed Dec 9 (Fed day; trader runs after the 11 AM PT decision).
- E plan for Mon Dec 7 (first E day): QQQ put debit spread, max risk $300, invalid above 677 (lower highs, gap-down
  rejection at the 20-day, AI news; $300 not $500 because of Fed/CPI). Watch list, not traded: AAPL (uptrend, RSI(2)
  4.6 at its 50-day 344.70, but no reversal candle yet), MSFT (sits on its 200-day 447, news bad), NVDA (too binary).
  Note: B holds bullish QQQ/SPY put spreads, E's idea is bearish QQQ: separate strategies, partly offsetting.
- Fix: E entries now skip an idea already past its invalidation price (AUDIT_LOG). Added lab/structure.py
  (trend/levels/candles table for the evening research).
- D: starts Mon; no D trades or scoreboard yet. Real-price test below says D's dip on IWM+DIA loses: proposal in BACKLOG #13.
- Tested BACKLOG #1 round 1 (results/2026-12-04-real-option-prices.md): 539 trades priced with real option bars
  (Feb 2024-Nov 2026). Real costs: C PF 2.39 (PASS), B 1.35 (WEAK: loses at paper costs and with a 4-day hold),
  A 1.43 on 41 trades (WEAK), D dip 1.09 (FAIL; SPY+QQQ 1.32, IWM+DIA 0.90). Real prices are worse than the model
  for all four. The edge needs fills near the close (day-average prices erase most of it).
- GitHub timers still not firing (timer test 0 runs). If not fixed by Monday, E's plan needs a manual start:
  Actions -> "E Research (place and manage)" -> Run workflow, after 10:00 AM ET.
- Next session: re-read E's plan against Monday's open (close_ids if QQQ breaks out over 677 or news flips);
  BACKLOG #1 round 2 (30-min option bars at the trader's time; deltas 0.25/0.35).

## 2026-12-04 (chat with C, 4:31 PT)
- C asked why the scripts didn't run. Still 0 scheduled GitHub runs today (trader, D, E, 2:05 PM refresh all missed);
  the only trader run was started by hand at 12:29. Workflows are active and the code is fine.
- Likely cause: the workflow files were all pushed by the `claude` account, and GitHub runs schedules as whoever
  last changed the cron line. Fix needs C (re-save the cron lines himself, or an outside timer). Notes only, no code changed.
- Retry at C's request (4:35 PT): re-saved the 9 cron lines (same times) and added a temporary 5-minute timer test
  workflow. Next: check whether timer-test.yml gets a "schedule" run; delete it either way once we know.
- 4:54 PT check: 0 scheduled runs for the 5-minute test in 20 min. Retry failed; account cause looks confirmed.
  Asked C to pick fix A or B. Test left in place to prove the fix.

## 2026-12-04 (auditor, 1:47 PT)
- Closes (Yahoo): SPY 728.08, QQQ 654.41, IWM 275.80. RSI(2) at the close: SPY 13.13, QQQ 22.76, IWM 43.60;
  all three below their 200-day average. Signals match the trader: B Loose entries SPY + QQQ; A and C none.
- Alpaca matches the rules and the ledger: B's SPY Dec 18 711/706 (0.90 credit, risk $410) and QQQ 634/629
  (1.01, risk $399); short put delta at the close -0.28 / -0.30; no open orders; positions = B's 4 legs. No ledger change.
- Medium: no scheduled GitHub Actions run has fired yet (trader, D, E all missed today's slots). Keep the Claude
  close check on as a backup until one is seen. Low: ledger is before ~$0.20 of Alpaca fees.
- D study re-check on unused 2007-2016: RSI<30 dip still profitable (SPY PF 1.24, IWM 1.18) but SPY 2010-2016 flat
  (PF 0.99). Costs for D's put spreads still untested (BACKLOG #1). 34 tests pass.
- Next run: confirm Monday's scheduled runs appear (morning numbers 5:20 AM, trader 12:20/12:38, D, E).

## 2026-12-04 (Claude close check, 12:39 PT, backup run)
- Live prices (Alpaca IEX; SIP returns 403 for the connector): SPY 727.78, QQQ 654.14, IWM 276.10.
  RSI(2): SPY 12.83, QQQ 22.51, IWM 51.75. SPY and QQQ below their 200-day average.
- A Small / C Big (classic): no entries, nothing open. B Loose (loose): entry signals on SPY and QQQ, but the
  trader already opened both spreads at 12:29-12:35, so nothing placed. No exits (rule position open, Dec 18 expiry).
- Alpaca positions = exactly B's 4 legs. No orb- orders or positions. No ledger rows added.

## 2026-12-04 (first live script trades)
- 12:29 PT manual start (scheduled 12:20 run didn't fire): B Loose opened SPY Dec 18 711/706 puts (0.90 credit,
  risk $410) and QQQ Dec 18 634/629 puts (1.01 credit, risk $399). Self-checks clean; ledger matches Alpaca.
- Fixed a small report bug (max risk shown at the limit price, not the fill). Claude close check not paused (blocked
  in this session; C to decide).

## 2026-12-04 (strategies D and E)
- C asked for D "Wild" (trades most days, combines setups, learns from itself) and E "Research" (Claude's
  research picks 30-60 day option trades). Built both; they start Mon Dec 7.
- D study (results/2026-12-04-wild-d.md, 24 versions): loose dip RSI<30 profitable on unseen 2024-2026 on all 4 tickers
  (PF 1.17-1.62); overbought fade lost on all 12 versions and was dropped; breakout reused from round 1 (PF 1.13).
- Evening research task now also writes E's plan and reviews D/E (one shared research session, C's idea).
- 34 offline tests pass.

## 2026-12-04 (hybrid build chat, later)
- C asked to start script paper trading now: trader-mode.txt = live (repo variables are blocked for this session).
  First live run: today ~12:20 PM PT (live B Loose SPY signal at 11:32). Claude close check stays on today as backup.

## 2026-12-04 (hybrid build chat)
- Built the "scripts + AI" hybrid from HANDOFF.md: GitHub Actions trader (same rules as the Claude close check,
  starts in DRY RUN), self-checks with notes/ALERTS.md and ntfy phone alerts, nightly data refresh, morning
  numbers with RSI-2 trigger prices, and a connection check that confirms a PAPER account.
- Checked the Alpaca API against the Dec 4 test orders (mleg credit = negative limit) and a live SPY option chain.
- 18 offline tests with a simulated Alpaca account: entries for A/B/C, exits (signal, no rule position, expiry),
  exact-leg closes with shared strikes, fill steps, risk-limit skips, paper refusal, once-a-day guard, checks,
  ledger, morning trigger prices (verified against lab.rsi2), refresh safety.
- No strategy rules changed. Claude close check still places the paper trades.
- Pushed. On GitHub: Check connection OK (paper account, data, option chain), Tests OK, and a manual dry run on
  real data planned B Loose SPY Dec 18 716/711 puts (RSI(2) 15.1, max risk $417). Checks clean.
- Next: 3-5 days of dry-run vs Claude close-check comparison (starts today 12:20 PM PT); then cutover (HANDOFF).

## 2026-12-04 (later, setup chat)
- Built three paper strategies (A Small, B Loose, C Big); added the loose RSI-2 version to lab/rsi2.py.
- Sizing study (results/2026-12-04-sizing.md): costs are per contract, so $1 spreads lose most of the edge.
- Added the research team: auditor (daily), evening research (daily), weekly review, morning brief with lab status.
- Decided: move non-AI work to GitHub Actions scripts with AI watchdog/review on top. Spec: notes/HANDOFF.md.
- Next: build the hybrid (needs C's Alpaca paper API keys as repo secrets).

## 2026-12-04 (setup, in chat with C)
- Round 1: 222 versions of 9 strategy types on SPY/QQQ. Only RSI-2 dip buying held up on unseen data
  (all versions profitable on SPY, QQQ, IWM, DIA, 2024-2026). First-hour breakout: weak pass. Video retest setup: failed.
- Options model: plain calls lose on RSI-2 dips (option prices deflate after the bounce); put credit spreads best.
- Sizing study: trading costs are per contract, so $1 spreads lose most of the edge; $5 spreads keep it.
- Test round trip on Alpaca paper: -$22 on a $1 SPY put spread. Mid-price limits did not fill; fills came near the natural price.
- Fixed: rsi2 state flags missed same-day entries/exits (verified on 380 replayed days).
- Live from today: A Small ($1, $2k), B Loose ($5, $5k), C Big ($5, $5k). See README.
- Next: re-test RSI-2 put spreads with REAL historical option prices (Alpaca option bars since Feb 2024) instead of the model.
