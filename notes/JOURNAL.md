# Lab journal (newest first)

Each run adds a dated entry: what it did, what it found, what it changed, what the next run should look at.

## 2027-01-01 (evening research, 4:45 PT, market closed for New Year's Day)
- Market: no session today; last close Dec 31 (S&P 500 -0.9% to ~7,266, 4th loss in a row; 2026 +6.1%; 10-yr 5.20%;
  WTI +5.9% to 80.87). New today: the US and Israel resumed strikes on Iran (Trump confirmed on Truth Social; IDF:
  opening strikes on commanders, missile launch sites and air defenses; explosions reported in Tehran, Isfahan,
  Mashhad, Qom and more; Iran fired ballistic missiles at Israel; Iran's navy says two tankers hit mines east of
  Hormuz, unconfirmed; Trump: Iran's energy sites "obliterated" if it hits regional energy). Futures reopen Sunday
  6 PM ET: oil likely up, gap risk both ways for every open lab trade (all long index dips).
  Mon Jan 4: S&P Global manufacturing PMI (final) 9:45 ET, construction spending 10:00 ET; no big earnings, no Fed speaker
  listed; CES media days. Week: ISM manufacturing + JOLTS Tue 10:00; ADP Wed 8:15, Fed's Barkin 8:30 and Daly 1:00 PM
  (both 2027 voters); ISM services + claims Thu; jobs report Fri 8:30 (consensus +60-70K, 4.1%). No mega-cap earnings.
  January hike odds ~87% (CME, Dec 31 close). Regime unchanged: SPY 723.41 under its 50-day 733.79 and 200-day 734.29,
  on its 20-day 720.61 (Dec 31 low 718.71); QQQ under 50/200; IWM under all three; RSI(2) 3-7 (XLV the only ETF over
  its 200-day, RSI(2) 13.94: a down Monday could give C2 an XLV signal).
- E: no trade for Mon Jan 4 (plans/E.json rewritten: ideas [], close_ids []; E holds nothing). News and trend say
  bear, but E's executor would buy at ~10:10 ET after any gap with news-inflated option prices, SPY sits on its
  20-day/Dec 31 low at RSI(2) 6, and ISM/jobs fall inside the first 5 sessions. Past military-shock days in the repo
  data (11 cases 2020-26): SPY median reaction day +0.06%, up 20 days later 9 of 11; the exception is the real war
  start (Mon Mar 2 2026: gap -1.06%, day +0.06%, then -7.62% in 20 days, IWM -8.17%), and today is a resumption of
  that war. E_LESSONS: process note. Monday evening: plan with real post-strike prices (bear = a bounce that fails
  under ~734; bull = oil/yields easing and SPY back over 740.5), with ~1 ATR (~10.8) of room to the exit.
- D ($4,764.45, no trades today): breakout is the part that works (17 trades, PF 1.09); IBS 4 closed / -$55.53 and
  dip 0 of 3 / -$217 still learning. Dec 31 marks (Alpaca): D QQQ Jan 12 665/660 2.33 vs 1.09 credit = -$124 (exits
  Monday at the trader run), IWM Jan 12 258/253 1.25 vs 0.78 = -$47 (exits Jan 5), IBS QQQ 3 -$35.82, IWM 9 -$19.18.
  B: SPY Jan 13 720/715 1.65 vs 0.73 = -$92, QQQ Jan 13 655/650 1.57 vs 0.96 = -$61 (exit Tue Jan 5). Account equity
  $98,894. Nothing broken; no rule change proposed.
- Research: BACKLOG #35 oil-shock guard for D's IBS part (lab/oil_guard.py, results/2027-01-01-oil-guard.md; design
  committed first 4b2b2dd; new data/futures/cl_daily.csv = WTI CL=F Aug 2000 - Dec 2026). 10 versions (skip IBS
  entries when WTI rose > 5/10/15% over 5/10/20 days), build Oct 2000-2016, unseen 2017-26, doubled cost. Pick oil
  20d/5%: build score 6.97 vs live 6.61, but unseen 8.90 vs 9.11 (85% of live's $), nearby 0 of 8, and the trades it
  blocks were not worse ($7.58 vs $7.41 a trade on build) = FAIL. Dips right after oil spikes are as good as other
  dips; C's classic signal split by oil flips sign too. No proposal. 137 tests pass (4 new oil-guard tests).
- Next: Monday: trader closes D's QQQ dip spread; the auditor checks fills on what may be a gap day. Monday evening:
  E plan from real post-strike prices. Backlog still has no testable `todo` (#18/#20 wait on C): Saturday's review
  must add ideas.

## 2026-12-31 (evening research, 4:45 PT)
- Market: S&P 500 -0.9% to ~7,266 (4th straight loss; 2026 +6.1%, the weakest year since 2022, down every month
  Sep-Dec), Dow -441 to 49,521, Nasdaq -0.96% to 24,493. Why: NYT report that Trump is weighing new strikes on Iran
  (Brent +7.1% to $90.33, WTI +5.9% to $80.87), 10-yr 5.20% (highest year-end close since 1999) with January hike
  bets, and a 15% refined-copper tariff from Jan 1 (copper +8%). NVDA -1.3% to 134.85 (about -28% in 2026).
  Regime: SPY 723.41 under its 50-day 733.79 and 200-day 734.29, over its rising 20-day 720.61 (low 718.71); QQQ
  under its 50/200-day; IWM under all three; RSI(2) SPY 6.0, QQQ 5.1, IWM 2.9 after 4 down days. Fri Jan 1 closed.
  Mon Jan 4: S&P Global manufacturing PMI (final) 9:45 ET, construction spending 10:00 ET; no big earnings or Fed
  speakers listed. Week: ISM manufacturing + JOLTS Tue, ADP Wed, ISM services Thu, jobs report Fri Jan 8 (forecast
  +70K, 4.1%); CES Jan 6-9; FOMC Jan 26-27 (~83% hike odds as of Dec 22). Every open lab trade is long the market
  into a 3-day weekend of Iran headlines (gap risk both ways).
- E: no trade for Mon Jan 4 (plans/E.json empty, no close_ids; E holds nothing). News and trend bearish, but price
  is mid-range (SPY 685-740) and deeply oversold; IWM closes like tonight's (under all three averages, RSI(2) < 10,
  289 since 2001) were higher 20 days later 60% of the time = any day, so a bear spread would be right ~40% (E needs
  ~57%). E_LESSONS: lesson for the closed SPY call debit (-$122, closed at mid 3.65 Thu 10:11 ET; the 726.5 hard
  stop would have hit later that day at ~3.0-3.4): the nearest exit (close under the 200-day) sat ~3.5 points from
  entry = 1/3 of an ATR; next time demand ~1 ATR of room and count an event in the first 3 sessions against the trade.
  E closed P/L -$233 on 2 trades ($4,767). Watch for Tuesday's plan: a bounce that stalls under SPY's 50/200-day
  (~734) and turns down (bear, wrong over 740.5), or oil/yields easing with SPY reclaiming 740.5 (bull).
- D ($4,764.45, -4.7%): breakout is the part that works, barely (17 trades, 9 wins, +$36.98, PF 1.09). IBS 4 closed /
  -$55.53 (learning), open QQQ 3 (-$38) + IWM 9 (-$24). Dip 0 of 3 closed / -$217 (learning), open QQQ Jan 12 665/660
  (marked ~-$124 of $391; QQQ under the 665 short put; exits Mon Jan 4) and IWM Jan 12 258/253 (~-$47; exits Jan 5).
  Nothing broken; no rule change proposed.
- Research: BACKLOG #34 cheaper crash guard for D's IBS part (lab/ibs_guard.py, results/2026-12-31-ibs-guard.md;
  design committed first a36fd4e; 14 versions, build 1993-2016 / unseen 2017-26, doubled cost, day-by-day $ book).
  Pick streak 3/40 (pause a ticker 40 days after 3 losses in a row): build score 13.89 vs live 8.65 / depth10 11.37,
  unseen 100% of live's $ with a smaller drawdown (-$625 vs -$731), nearby 5 of 8, but the 2007-09 drawdown is
  unchanged (-$827) = FAIL (design needed both old crashes). depth10 still the only two-crash insurance (costs 26% of
  2017-26 profit). No proposal; D's IBS stays as is. 133 tests pass.
- Next: Mon Jan 4: trader closes D's QQQ dip spread; B/D's other spreads exit Jan 5; E's executor has no plan.
  The backlog has no testable `todo` left (#18/#20 wait on C, #23/#29 proposals): Saturday's review must add ideas.
  Monday's evening session: if nothing new is added, re-check an open question (e.g. the IBS exit-day re-entry gap,
  or fill the Dec 5-21 2016 data hole from data/old).

## 2026-12-31 (auditor, 1:51 PT)
- Market: SPY -0.85% to 723.41 (4th down day, under its 200-day 734.29), QQQ -1.06%, IWM -0.96%, DIA -0.91%.
  RSI(2) at the close: SPY 6.05, QQQ 5.11, IWM 2.92, DIA 5.67, XLK 4.54, XLV 13.94, XLI 4.74.
- Trades: none from the trader (B and D already in their Dec 29/30 rule trades; no classic signal: everything
  but XLV under its 200-day, XLV RSI(2) 13.94). E closed its SPY Feb 5 732/739 call debit at 7:10 AM PT as
  planned: 3.65 credit vs 4.87 paid = -$122 (E closed P/L -$233). D breakout short 26 SPY 721.10 -> 722.79 at
  15:45 ET = -$43.83 (17 trades, PF 1.09; D $4,764.45). No A order.
- Checks: my RSI(2) recompute = the report on all 7 tickers; IBS QQQ 0.47, IWM 0.45, DIA 0.36 = SIP bars (no buy,
  no sell; SPY skipped while the breakout held SPY); breakout range, stop, size and target = the rules. Positions
  = ledger; no open orders; ledger = Alpaca fills; cash = ledger - open trades - fees (within $0.05: today's fees
  not all listed yet). Nothing changed in the ledger. All jobs ran. 133 tests pass.
- Research: no new pass. #33 (FAIL) reproduces byte for byte; its design text did not change after the design commit.
- Open into the long weekend (all long the market, all under water at the close): B SPY Jan 13 720/715 and QQQ
  Jan 13 655/650 (exit Tue Jan 5), D QQQ Jan 12 665/660 (QQQ under the 665 short put; exit Mon Jan 4) and IWM
  Jan 12 258/253 (exit Jan 5), IBS QQQ 3 (sell by Jan 6) and IWM 9 (by Jan 7). Account equity $98,890.16.
- Next: Fri Jan 1 closed. Monday: D's QQQ dip spread closes at the trader run; E writes its closed-trade lesson
  (real fill -$122; waiting for the morning check after the 200-day break cost ~$38 vs the Dec 30 closing mid).

## 2026-12-30 (evening research, 4:45 PT)
- Market: S&P 500 -0.84% to 7,331.44, Dow -0.98% to 49,962.51, Nasdaq -0.83% to 24,729.82, Russell 2000 -1.53% to
  2,645.17 (3rd down day); VIX 16.82 (+8.2%), 10-yr 5.06%. Why: FOMC minutes (Dec 9 hike to 4.00-4.25%): almost all
  officials see more hikes ahead, a couple wanted a half point; January hike odds ~85% (CME via AP); chips weak before
  Friday's export-bill law (NVDA -2.5%, META -2.3%, GOOGL -1.2% after its Gemini code theft; cybersecurity names rallied).
  Thu Dec 31: jobless claims 8:30 ET (~188K expected), full session (Alpaca calendar), no big earnings; Fri Jan 1 closed;
  next FOMC Jan 26-27. Regime: SPY 729.61 back UNDER its 200-day (733.99) and 50-day (734.66), over its 20-day 721.26
  (C/CW can't trade SPY again until it closes over the 200-day); QQQ under its 200-day, IWM under all three; RSI(2)
  SPY 13.8, QQQ 13.1, IWM 5.8. Every open lab trade is long the market into the long weekend.
- E: CLOSE SPY Feb 5 732/739 call debit at Thursday's first check (plans/E.json close_ids res-SPY-20261228-open; no new
  idea). The Dec 29 rule fired (close under the 200-day); trend, level and higher-low pillars all broke; only the 726.5
  hard price was left (today's low 726.93). Closing quotes 732C 13.60/13.75, 739C 9.60/9.70: mid 4.03 (-$84), natural
  3.90 (-$97). No new trade: SPY mid-range 685-740 at RSI(2) 14; IWM is the one clean bear chart but on 2006-26 IWM
  closes under all three averages with RSI(2) < 10 (220 cases) were lower 20 days later only 40% (= any day); E needs
  ~57%. E_LESSONS: process note; the closed-trade lesson with the real fill goes in Monday.
- D ($4,808.28, -3.8%): breakout is the part that works (16 trades, 9 wins, +$80.81, PF 1.22; +$65.22 today). IBS 4
  closed / -$55.53 (PF 0.46), open QQQ 3 (-$15) + IWM 9 (+$3). Dip 0 of 3 closed / -$217, open QQQ Jan 12 665/660 (~-$56)
  and IWM Jan 12 258/253 (~+$2). Today's SPY dip got no fill (fill cost, #18 waits on C). Nothing broken; no proposal.
- Research: BACKLOG #33 D's IBS on more tickers / bigger cap (lab/ibs_more.py, results/2026-12-30-ibs-more.md; design
  committed first; 15 versions + 7 nearby, build 2017-21 / unseen 2022-26, doubled cost). Pick idx7 (+ XLI/XLK/XLV,
  2 x $2,500) beat live on unseen ($2,934 vs $2,467, score 5.96 vs 4.74) but only 3 of 7 nearby beat live = FAIL. After
  looking: with same-day signals in random order the edge vanishes (sector ETFs signal on the same days; the gain came
  from the "index first" order). Bigger cap = leverage (drawdown grows in step). 4 x $1,250: a wash on 1993-2026.
  No proposal; D's IBS stays as is. 133 tests pass.
- Next: Thu: E's executor should close SPY (~7:10 AM PT; auditor checks the fill). Monday: E closed-trade lesson.
  Next evening idea: #34 (only matters if C wants an IBS guard); the backlog is thin again: Saturday's review should add.

## 2026-12-30 (auditor, 1:51 PT)
- Trades: B opened SPY Jan 13 720/715 (0.73 credit, $427 risk) and QQQ Jan 13 655/650 (0.96, $404) on loose
  RSI(2) 13.1 / 11.93. D opened an IWM Jan 12 258/253 dip spread (0.78, $422; RSI(2) 5.3) and bought 9 IWM shares
  on IBS 0.11 ($2,359). D breakout short 27 SPY 731.87 -> 729.45 = +$65.22 (16 trades, PF 1.22; D $4,808.28).
  No classic signal (SPY now under its 200-day; C, C2, CW correctly idle); no A order. My RSI(2) recompute = the
  report on all 7 tickers; IBS and breakout levels = SIP bars. Ledger = Alpaca; cash = ledger - open trades - fees
  (exact; $0.15 of today's fees not listed yet). Nothing changed in the ledger.
- Low: D's SPY dip got no fill at 1.03 / 1.01 / 0.85 and was canceled, 3 minutes after B filled the same spread at
  0.73. DIA skipped at natural ($460 risk > $450). Rules followed; known fill-cost issue (#18 waits on C).
- Low, fixed: the nightly data refresh dropped one day a night from the start of the daily files, so the research
  hole after data/old (2006-2016) had grown to Dec 5-21 2016 (13 days). lab/refresh.py now keeps the older rows
  (adjusted closes rescaled); new test, 133 pass. The existing hole stays: the weekly review decides.
- Low (research): #32 reproduces exactly; on 10 sector ETFs 2017-26 the turn of the month is profitable (median PF
  1.61) but no better than random days (median p 0.21): WEAK confirmed.
- E: no plan, no order. SPY low 726.93 stayed over the 726.5 stop; mid 4.03 vs 4.87 paid. SPY CLOSED under its 200-day
  (729.61 vs 733.99), the Dec 29 trigger: tonight's research should put res-SPY-20261228-open in close_ids.
- Jobs all ran (morning 13:20 UTC, E 4 slots, trader acted 20:20, D Wild 39, clock 108 so far); refresh due 22:05 UTC.
- Next: Thu Dec 31 full day. Exits (3 trading days; Jan 1 closed): D's QQQ dip spread Mon Jan 4; B's SPY and QQQ
  spreads and D's IWM spread Tue Jan 5. IBS QQQ sells by Jan 6, IWM by Jan 7, or at IBS > 0.8. Every open trade is
  long the market into Friday's chip-bill law: rules followed, worth watching.

## 2026-12-29 (evening research, 4:45 PT)
- Market: S&P 500 -0.34% to 7,393.40, Dow -0.05% to 50,455.94, Nasdaq -0.61% to 24,936.33, Russell 2000 -0.2% to
  2,686.33; VIX 15.55, 10-yr 5.06% (highest since early Dec). Why: Micron -4.5% led chips lower (memory price worries,
  China's CXMT; SMH -1.7%, NVDA -1.2%, GOOGL -1.6% after disclosing a Gemini code breach); the chip export bill becomes
  law Friday without Trump's signature (China: "resolute countermeasures"); rising yields, ~82-85% January hike odds;
  Yahoo notes an S&P price "death cross" (dividend-adjusted SPY: 50-day 735.34 still over the 200-day 733.66). Cuba
  strike shrugged off. Wed Dec 30: FOMC minutes 2:00 PM ET (Fed calendar), Chicago PMI; Thu Dec 31: jobless claims,
  full session (Alpaca calendar); Fri Jan 1 closed. No big earnings. Regime: SPY 0.4% over its 200-day, QQQ/IWM/DIA under.
- E: no new trade for Wed Dec 30 (plans/E.json empty, no close_ids). Keep SPY Feb 5 732/739 calls (mid 4.43 vs 4.87,
  -9%; natural 3.70): over the 50/200-day, 726.5 not hit; second close under 738.91 and a hair-lower low 734.55 = a wobble.
  Next session: if SPY CLOSES under its 200-day (~733.7), list res-SPY-20261228-open in close_ids. No second idea: the
  only fresh setup is a GOOGL bear (under the 50/200-day, lower highs 301.45/296.69, breach news) but RSI(2) 17 and it
  sits mid-range over 259-262.5 support; minutes come after both executor runs; bear crosses were coin flips (#30).
- D ($4,743.06, -5.1%): breakout passed its 15-trade check (8 wins, +$15.59, PF 1.04: stays on, about break-even);
  IBS 4 closed / -$55.53 (0.46), QQQ 3 shares open (+$0.78); dip 0 of 3 closed / -$217, QQQ Jan 12 665/660 open
  (-$14 at the close; exits Mon Jan 4). Nothing broken. D is long QQQ twice (dip + IBS) into Friday's chip-bill law:
  rules followed, worth watching. No new proposal.
- Research: BACKLOG #32 turn of the month in shares (lab/tom_shares.py, results/2026-12-29-tom-shares.md; design
  committed first, 20 versions, seen 2006-26 / unseen 1993-2005, doubled cost). Signal passes the rule (backlog rule
  unseen PF 1.72, 4 of 4; pick E4 X3 1.59; neighbours 5 of 5) but vs random days it is borderline (p 0.06-0.34) and
  absent in 2006-16 (p 0.49-0.68): mostly drift. As a D part it FAILS: sharing IBS's 2 slots it blocks better IBS
  trades (2006-16 $6,662 -> $5,368, DD -$827 -> -$1,318); own SPY slot deepens drawdowns. WEAK / FAIL, no proposal.
  Data fix inside the study: Nov/Dec 2016 turns skipped (Yahoo files miss Dec 5-14 2016). 132 tests pass.
- Next: E: watch SPY vs 733.7 (200-day) after the minutes; Saturday's review weighs #31 (auditor: weak on sector ETFs)
  and now #32. Next evening idea: #33 (IBS on more tickers / bigger cap), then #34.

## 2026-12-29 (auditor, 1:51 PT)
- Trades: D opened a QQQ dip spread (Jan 12 665/660 puts, 1.09 credit, $391 risk; RSI(2) 29.08 < 30) and bought 3
  QQQ shares on IBS 0.19 ($2,023). D breakout short 27 SPY 736.62 -> 736.11 = +$13.74 (15 trades, PF 1.04: not
  benched; D $4,743.06). No classic or loose signal (B, C, C2, CW correctly idle); no A order. My RSI(2) recompute =
  the report on all 7 tickers. Ledger = Alpaca; cash = ledger - open trades - fees (exact; $0.05 of today's fees not
  listed yet). Nothing changed in the ledger.
- Low: the QQQ IBS buy was borderline (0.19 at the check, 0.20 at the signal price seconds earlier, 0.24 at the close:
  the research's close rule would not have bought). Known timing gap, rules followed.
- Low (research): #31's IBS depth-10% guard is weaker on 10 sector ETFs it never saw (2017-26, doubled cost): median
  PF 2.00 -> 1.39, 8 of 10 profitable (XLC, XLE lose), $ drawdown -$609 -> -$585 only, and depth 15%/20% make XLE's
  drawdown deeper. Insurance with a bigger premium than the write-up shows; the Saturday review should weigh it.
  The study itself reproduces exactly and follows the rules (build-only pick, costs, 22 versions reported).
- E: no plan, no order; SPY spread mid 4.43 vs 4.87 paid (yesterday's medium item still open: +50% can't fire).
- Jobs all ran (morning 13:20 UTC, E 4x, trader acted 20:20, D Wild 36+2, clock 107 so far); GitHub's late timer
  started a few extra runs, harmless. No live code change; 132 tests pass.
- Next: D's QQQ dip spread should close at the trader run Mon Jan 4 (3 trading days; Jan 1 closed); QQQ IBS shares
  sell at IBS > 0.8 or on Wed Jan 6 (5 days). Wed: FOMC minutes; Thu Dec 31 normal close.

## 2026-12-28 (evening research, 4:45 PT)
- Market: S&P 500 -0.16% to 7,418.97, Dow -0.11% to 50,481.92, Nasdaq -0.38% to 25,090.63, Russell 2000 -0.34%; VIX 15.43
  (+4.1%), 10-yr 5.04%, crude 80.19. Why: Trump said Sunday he will NOT sign the chip export bill ("does serious damage to
  our relationship with China") but it is still set to become law (~Jan 1-2; Yahoo); memory chips fell early (Micron,
  Sandisk -4% at the open); a US military strike on Cuba (FAA closed Cuban airspace, cruise lines down). Dip bought: SPY
  gapped to 736.55, low 734.78, closed 738.58 (88% of range). Tue Dec 29: Case-Shiller/FHFA home prices 9:00 ET, Dallas Fed
  services 10:30, $44B 7-yr auction 1 PM; no big earnings. Wed: Chicago PMI, FOMC minutes. Thu Dec 31 normal close
  (Alpaca calendar), Fri Jan 1 closed. Regime: SPY 0.7% over its 200-day (C/CW can trade SPY on RSI(2) < 10); QQQ, IWM,
  DIA under theirs.
- E: no new trade for Tue Dec 29 (plans/E.json empty, no close_ids). Keep the SPY Feb 5 732/739 call debit (paid 4.87;
  closing mid 4.75, -$12): over the 50-day 735.83 and 200-day 733.25, higher lows intact (734.78 > 726.94), close 0.33
  under the Dec 2 high 738.91 (wobble, not a break). Real exits: SPY < 726.5, mid 2.44 (-50%), or Jan 26 (10 days left);
  +50% can't fire (max +$213). No second idea: SPY is already held; QQQ sits under its 200-day with the chip bill
  pending; IWM drifts at its 20-day under falling 50/200-days (bear crosses were coin flips in #30); AMZN/META/AAPL/MSFT/
  TSLA strong-or-mixed charts can't be bought by the executor (cost over the width); NVDA bear only < 130.35 (141.85).
  FOMC minutes Wed. E_LESSONS: process note (price a weekend-old plan at SPY +/-1% before trusting the shape).
- D ($4,729.32, -5.4%, flat): breakout 14 trades / 7 wins / +$1.85 (PF 1.01): its next trade is the 15th; a loss over
  ~$42.70 benches it (PF < 0.9). IBS 4 / 2 / -$55.53 (0.46), dip 3 / 0 / -$217. No part is clearly working yet; nothing
  broken. Floor $4,000 is $729 away. From #31: a depth guard on D's IBS part is now a candidate (below), not a change.
- Research: BACKLOG #31 crash guard for the downtrend share dips (lab/crash_guard.py, results/2026-12-28-crash-guard.md,
  22 versions, build 1993-2016 / unseen 2017-26, doubled cost). IBS (D's rule) + skip when >10% under the 200-day: PASS
  (candidate): build PF 1.75 -> 2.07, worst drawdown -46.1% -> -16.0%; unseen 2.43 -> 1.85, -11.0% -> -8.8%, 4 of 4,
  nearby 2 of 2. It is insurance: at D's size the 2000-02 $ drawdown -$1,536 -> -$704, but 2017-26 profit $4,682 ->
  $2,879 (the skipped deep dips made money). RSI (C's rule, #29) + depth 15%: PASS by the rule but weak (unseen drawdown
  -24.6% -> -24.3%, DIA 0.98, no $ drawdown cut at D's size). Stops 3-8% make drawdowns worse. Depth guards do nothing in
  fast crashes (2020). New BACKLOG #34 (IBS losing-streak pause / half size when deep). 132 tests pass (no live code).
- Next: auditor + Saturday review re-check #31's IBS depth-10% guard (e.g. 9 sector ETFs, 1993-2005 alone); C decides
  any D rule change. Next evening idea: #32 (turn of month in shares). Tomorrow: E executor has no plan; watch SPY vs
  736/739 and 726.5; D breakout's 15th trade.

## 2026-12-28 (auditor, 1:51 PT)
- Trades: E opened its SPY call debit (Feb 5 732/739 calls, 4.87 debit, $487 risk; mid 4.73 -> halfway 4.95 -> filled
  4.87). D breakout long 27 SPY 738.05 -> 738.09 = +$1.07 (D $4,729.32; breakout 14 trades, PF 1.01, next trade is
  the 15-trade bench check). No RSI(2) signal anywhere (lowest RSI(2) 50.8, IWM), no IBS under 0.2 (SPY skipped with
  the breakout open). No A order. Ledger = Alpaca; cash = ledger - E's open debit - fees (exact but $0.05 not posted yet).
- MEDIUM (open, C decides): E's spread cost 70% of its $7 width, so its +50% take-profit (7.31) can never fire; the
  most it can make is $213 (+44%) vs $487 risk. The Dec 24 plan priced ~58% on Thursday's quotes; Monday's lower SPY
  moved the 0.60-delta long to 732. The executor has no "cost under 2/3 of the width" guard. On real 2024-26 curves the
  live picker's SPY call spreads cost a median 64% of the width and took profit only 26 of 140 times (74 ended at 10
  days left). Options: guard in the executor, take profit at half the max gain, or leave it.
- Alpaca's equity ($99,078.18) marks E's spread at 2.03 from wide after-close quotes; the mid is 4.75 (-$12).
- Jobs all ran (morning 13:20, E 4x, trader acted 20:20, D Wild 36, clock 107 so far). No live code change; 132 tests.
- Next: tonight's E review should plan on a Jan 26 time exit (max +$213), not +50%; first crack still a close under
  736.45-738.91 (today 738.58, inside that zone). D's next breakout trade is its 15th (bench check at PF < 0.9).

## 2026-12-26 (weekly review, Sat 10:13 PT)
- results/2026-12-26-weekly-review.md. Scoreboard since Dec 4 (account flat, after fees): B $4,772.13 (-4.56%, 4 closed,
  0 wins), C $5,000, C2 $5,000, CW $10,000 (no signals: the rally kept RSI(2) far above 10), D $4,722.55 (-5.55%: dip 0/3
  -$217, breakout 6/13 +$0.78 PF 1.00, IBS 2/4 -$55.53), E $4,888.70 (-2.23%). Total $34,383.38 (-$616.62, -1.76%;
  -$65.61 on the week, all D's breakout + fees). 25 closed trades: too few. Cash = ledger - $7.09 fees, exact.
- No new spread fills (16 fills $258 vs first mid; 8 round trips avg $32.25, unchanged).
- C2 (lab/weekly_dec26.py): C's rules on 6 NEW ETFs (SMH, XBI, KRE, XOP, IYR, XRT), real option prices: 75 of 144
  signals priced (54 no trade, 15 over the cap); TP PF 2.31 doubled / 1.70 at $0.09 / 0.79 live; SMH = 83% of the profit,
  without it 1.22 doubled, 0.87 at $0.09. Verdict keep on watch (signal fine before costs, liquidity is the wall).
- CW: 3:30 PM, all 81 trades, without best 5/10: doubled 2.19 / 1.84, live $32 1.31 / 1.05 (C at $32: 1.06, 41% bootstrap
  chance PF < 1). Verdict keep. IBS: 4 trades, no signal since Dec 16; SPY skipped 10 of 14 days (cost ~1 entry).
- This week's research: #26 confirmed (leave-best-out, bootstrap), #27 confirmed on 1993-2005 (all 18 versions profit
  under the 200-day, but QQQ 2000-02 drawdowns -30% to -55%), #30 rejected (bull50 0.77-0.81 on 1993-2005 vs weekly
  calls 0.74-0.75). New data: data/old/*_1993_2005.csv (SPY, QQQ, IWM, DIA, VIX), data/c2/ 6 new ETFs (2023-26),
  data/options/weekly_1226_put_bars.csv. B probation: cost test can't be passed (unchanged).
- Clock: every weekday job ran (144/144 D Wild); Dec 25 the clock fired but the jobs did nothing. 132 tests pass.
- BACKLOG: new #31 crash guard for downtrend share dips (1, before #29), #32 turn-of-month shares for D (2), #33 D's IBS
  on more tickers / bigger cap (2). #18 patient orders stays first (waits on C).
- Next: Mon Dec 28 E executor opens the SPY call debit unless SPY is under 726.5; Wed FOMC minutes; Thu Dec 31 normal
  close, Fri Jan 1 closed (Dec 31 expirations: watch for holiday strikes). Evening research: #31 first (daily data only).
  C decides: retire B, #18, #29 (after #31).

## 2026-12-25 (evening research, 4:45 PT; Christmas, market closed)
- Market: closed today. Last session Thu Dec 24 (half day): S&P 500 +0.71% to 7,430.93, Dow +0.86% to 50,539.15, Nasdaq
  +0.63% to 25,187.15 on light volume (10.4B shares vs 18.6B average); SPY 740.23. Christmas news: Trump told reporters
  Thursday evening "You know I'll sign it, but a lot of the details are up to the president" (chip export bill, deadline
  Jan 1; one aggregator headline says he signed it Dec 25, not confirmed by CBS/Axios/others as of 3:36 PM ET). China's
  foreign ministry: stop or "China will take resolute countermeasures"; Reuters (second-hand): Beijing weighs a broad
  rare-earth export curb, possibly a ban, and the Dec 23 truce extension does not cover the chip curbs. NVDA -0.68%
  after hours (140.86). Mon Dec 28: goods trade balance (-145.7B est.) and wholesale inventories 8:30 ET, nothing big;
  Tue Case-Shiller; Wed Chicago PMI, FOMC minutes 2 PM ET; Thu claims; Fri Jan 1 closed. No E-universe earnings.
- E: Monday's plan KEPT (plans/E.json rewritten, same idea): SPY call debit, $500, wrong under 726.5. The news is the
  same risk the Dec 24 plan listed (sign + Chinese retaliation), now firmer; price says nothing new until Monday.
  Structure re-check (Dec 24 Feb 5 quotes): long 736 delta 0.60, short 744 delta 0.51, ~4.65 on $8 = only ~$10 per SPY
  point, so the 726.5 wrong price (~-30%) is the real stop, not -50% (the Dec 24 note had it reversed); +50% needs SPY
  ~760 by ~Jan 26. #30 below: the 50-day reclaim setup made money since 2017 (PF 1.32) but lost in 2026; the pre-set
  drop rule did not fire. Other watches: drop "QQQ over its 200-day" as a stand-alone trigger (#30); NVDA bear only
  < 130.35. No close_ids (E holds nothing; Alpaca flat, no open orders; no E trade closed). E_LESSONS process note.
  Account cash $99,361.16 = ledger minus fees (Dec 24's $0.43 of fees posted after the auditor ran).
- D ($4,728.25, -5.4%, flat, no trade since Dec 24): breakout 13 / 6 wins / +$0.78 (PF 1.00), 2 trades from its
  15-trade bench check; IBS 4 / 2 / -$55.53 (0.46); dip 3 / 0 / -$217. Nothing broken. No proposal.
- Research: the backlog had no testable idea, so added and tested #30 (E's watch triggers traded mechanically with E's
  live spread and exits; results/2026-12-25-e-triggers.md; lab/e_triggers.py; design committed before results; 4 new
  tests). WEAK: bull50 (cross over the 50-day above the 200-day) passes the rule (unseen 2017-26 PF 1.40 at doubled cost
  vs 1.24 for a call spread every week, 3/3 tickers, nearby 4/4; build 1.08), but vs random days luck p 0.23-0.30 and it
  lost in 7 of 21 years incl. 2026. bear200 fails (nearby 1 of 2); bear triggers lost on 2006-16. bull200 is the worst
  trigger (0.67 / 0.88). Real 2024-26 prices agree in sign with the model on 87-91% of trades. No rule change, nothing
  for C to approve.
- Next: Mon Dec 28 E executor (~10:10 ET): it skips the entry if SPY is under 726.5; check the spread it picks (cost
  under the $500 natural cap, ~Feb 5) and the fill vs mid. Watch the chip-bill signing and China's answer (rare earths).
  Mon evening: keep/close on the pillars (first crack = a close back under 736.45-738.91). Sat Dec 26 weekly review: the
  backlog is empty again (add ideas), re-check #27 before #29 goes to C, #30 needs no re-check unless it wants one.

## 2026-12-24 (evening research, 4:45 PT)
- Market (half day, 1 PM ET): S&P 500 +0.71% to 7,430.93 (highest close since Nov 13), Dow +0.86% to 50,539.15,
  Nasdaq +0.63% to 25,187.15, Russell +0.47% to 2,701.40, VIX 14.82 (-5.5%); SPY 740.23 (+0.79%), QQQ 680.84, IWM 268.07.
  Why: US-China truce extended 6 months to Jul 10, 2027 (China pauses rare-earth export curbs for lower US tariffs);
  megacaps up (MSFT +1.4%, GOOGL +1.2%, AAPL +0.95%, META +0.9%, NVDA +0.7%); oil lower (WTI 80.93). Chip export bill:
  Yahoo's live blog quoted Trump "I'm going to sign it" (chips dipped, then recovered; NVDA -0.7% after hours), another
  source says he is skeptical; his decision is due by ~Jan 1 and Beijing is weighing rare-earth curbs if he signs.
  10-yr 5.03%, January hike odds ~85%. Fri Dec 25 closed; Mon Dec 28 thin (no big US data found); FOMC minutes Wed
  Dec 30; bonds close 2 PM ET Dec 31; Jan 1 closed; jobs report Jan 8. No E-universe earnings.
- E: ONE idea for Mon Dec 28: SPY call debit, $500 cap, wrong under 726.5 (Dec 23 low 726.94). The Dec 23 bull watch
  trigger fired (close over the Dec 2 high 738.91). Pillars: trend (over its 20-day 720.70, 50-day 736.45 and rising
  200-day 732.85; the 50-day is still falling -4/5 days), momentum (higher highs 728.45/733.45/734.82/740.47, higher
  lows 724.55/726.94/736.27), catalyst (truce, Santa window to Jan 5, VIX under 15), level (over 738.91; overhead the
  Nov highs, 60-day high 779.08). First crack = a close back under 736.45-738.91. Against: RSI(2) 92.9, IBS 0.94, +8%
  in 7 sessions from 685.53, thin half-day volume (27.9M), 85% hike odds, FOMC minutes, chip-bill/rare-earth risk.
  Base rates (SPY 2006-26, closes, 20 days): after a fresh 50-day reclaim above the 200-day with RSI(2) > 85, +1.2%
  came before -1.0% 61% of 76 times (all days 55%); also under the 200-day in the last 10 days 53% of 15; late December
  above both averages 65-73% of 17. E needs ~57%: a modest edge. $500 cap, not $400: at $400 the picker can only buy a
  $5-6 spread at ~2/3 of its width (the +50% exit could never fire); at $500 a Feb 5 736/744-type spread costs ~4.2-4.7
  on $8 (Dec 24 quotes; strikes 736-740 were wide at the half-day close). The -50% stop (~SPY 731-733) likely acts
  before 726.5. No close_ids (E holds nothing; Alpaca flat, no open orders; no E trade closed since Dec 18). Other
  watches: QQQ bull only on a close over its 200-day 686.63; NVDA bear only < 130.35; IWM under its 50/200-day.
- D ($4,728.25, -5.4%, flat): breakout 13 / 6 wins / +$0.78 (PF 1.00; today -$28.26, long 11:30 ET, flattened 12:45
  ET on the half day); IBS 4 / 2 / -$55.53 (0.46); dip 3 / 0 / -$217. Breakout is the only part not losing, 2 trades
  from its 15-trade bench check. Nothing broken (auditor: ledger = Alpaca). No proposal.
- Research: BACKLOG #21 (B/D skip a new dip when FOMC, CPI or jobs is tomorrow) FAIL (results/2026-12-24-event-eve.md;
  lab/event_eve.py; 3 new tests, 128 pass; no new data). 12 versions, 0 candidates on the 2007-18 build at doubled cost:
  the eve-of-event dips made MORE money (B skipped PF 1.33 vs kept 1.18, D 1.34 vs 1.16). Unseen sector ETFs
  (XLB/XLC/XLP/XLU/XLY): B 0.86 vs 1.33 (luck p 0.04) but D 1.08, flips ETF by ETF; option trades lean the lead's way
  (B 0.45 on 15, D 0.43 on 45) but were mostly seen by #11 and B's 2026 flips. No proposal. The backlog has no testable
  `todo` left.
- Next: Mon Dec 28 E executor (~10:10 ET) opens the SPY call debit: check the spread it picks (cost under ~2/3 of the
  width) and the fill vs mid. Mon evening: keep/close on the pillars above. Sat Dec 26 weekly review: add backlog ideas,
  re-check #27 before #29 goes to C, look at E's first bull plan.

## 2026-12-24 (auditor, 1:51 PT)
- All clean, nothing for C to decide. Half day (1 PM ET close). One trade: D's breakout LONG 27 SPY at 740.32 (11:30 ET;
  the 10:30 ET bar closed over the first-hour high 739.94), flattened at 12:45 ET (15 min before the early bell) at
  739.27 = -$28.26 (D $4,728.25; breakout 13 trades, +$0.78, PF 1.00). Rules followed; ledger = Alpaca; cash
  $99,361.59 = ledger minus fees exactly.
- The trader acted in its 17:20 UTC half-day slot (39 min before the bell). No RSI(2) signal anywhere, live or at the
  close (my recompute = its report on all 7); IBS QQQ/IWM/DIA 0.46-0.92 at the close, SPY skipped for the breakout
  (rule). No positions, no open orders. All jobs ran; after-close starts did nothing (market-clock check).
- #28 (Dec 23 FAIL) reproduces byte for byte; one tie in B's pick, both choices fail unseen. No pass to re-check.
- Next: tonight's evening research: SPY closed 740.23, over its 50-day (736.45) and the Dec 2 high 738.91 = E's bull
  watch trigger for Mon Dec 28 fired on Thursday's close. Market closed Fri Dec 25.

## 2026-12-23 (evening research, 4:45 PT)
- Market: S&P 500 +0.82% to 7,378.44, Nasdaq +1.14% to 25,028.96, Dow +0.65% to 50,106.46 (first close over 50,000),
  Russell +0.36% to 2,686.51, VIX 15.77 (-9%); ETFs SPY 734.44 (+0.79%), QQQ 677.26 (+1.21%), IWM 266.77 (+0.45%). Why:
  Brent -3.5% to $90.65 (Trump: no immediate plans for new action against Iran); Trump told the WSJ the chip export bill
  "would likely cause a large-scale trade war" (he has until Jan 1; NVDA +4.36% to 140.81); US-China truce extended
  6 months to July 10, 2027 (3:50 PM). Against: core PCE 3.4% y/y (3-year high, 3.3% expected; +0.2% m/m), headline
  3.8%; January hike odds ~83-85%; 10-yr 5.02%. GDP Q3 4.3% final; durables -1.6%; new home sales 562K (650K expected);
  claims 181K (one source; moved up for the holiday). Thu Dec 24 closes 1 PM ET, Fri closed; FOMC minutes Wed Dec 30;
  Jan 1 closed. No E-universe earnings.
- Structure: SPY closed over its 200-day (732.49) but under its falling 50-day (736.98) and the Dec 1-3 highs
  (737.83-738.91) where it turned down to 685 by Dec 15; RSI(2) 85.7, IBS 0.95, bullish engulfing of Tuesday's doji.
  QQQ back over its 50-day (672.70), under its 200-day (686.25). IWM under all three (20-day 267.82). NVDA back over its
  20-day (137.90), under 50/200 (168.60/197.78), Dec 21 high 145.93 overhead. AMZN (RSI(2) 98.4) and META strong but
  E can't buy them.
- E: NO trade for Thu Dec 24 (plans/E.json empty; E holds nothing; Alpaca flat, no open orders; no E trade closed since
  Dec 18, so no new lesson). The bull watch trigger (SPY close over its 50-day) did not fire: 734.44 vs 736.98, with
  the Dec 2 high 738.91 just above. Half-day: the executor's only chance is ~10:10 ET in thin holiday quotes, then a
  4-day break; hot core PCE + hike odds argue against chasing RSI(2) 86. Watch for Mon Dec 28: bull = SPY closes over
  738.91 (above the 50-day and the Dec 2 high) -> SPY call debit, wrong under ~726.9 (Dec 23 low); bear = SPY back under
  its 20-day (719.40) -> IWM put debit; NVDA bear only on a close back into the Dec 17 gap (< 130.35).
- D ($4,756.51, -4.9%, flat): breakout 12 / 6 wins / +$29.04 (PF 1.09) = the only part in the black; IBS 4 / 2 /
  -$55.53 (0.46); dip 3 / 0 / -$217. No part at 15 trades. Nothing broken (auditor: ledger = Alpaca). #28 below says a
  trend filter would not save the dip part; its bench rule judges it at 15 trades.
- Research: BACKLOG #28 (B/D dip spreads only above the long average) FAIL (results/2026-12-23-dip-trend.md;
  lab/dip_trend.py; 4 new tests, 125 pass; saved daily option bars only). 16 versions competed (8 filters x B, D),
  picked on 2024-25 at doubled cost, checked on 2026. B: pick above the 150-day, build 1.53 -> unseen 0.86 (no filter
  1.25), nearby 0 of 9. D: pick above the 150-day +1% lost on its own build (0.87), unseen 1.59 (no filter 1.30), nearby
  4 of 8. At the live $32 round trip every version loses (0.19-0.61). Shares 2006-16: dips under the 200-day were the
  better half (B 1.57 vs 1.07, D 1.43 vs 1.03). Daily closes flatter thin legs (B's live QQQ 634/629: -$75 live, +$181
  close-priced). No proposal; supports the open "retire B" proposal. Fixed: lab.d_dip_tickers.load_all_bars crashed on
  the 30-min bar files added Dec 19/21 (now skips intraday files; AUDIT_LOG).
- Next: Thu Dec 24 auditor confirms D's breakout flattens at the 17:45 UTC check (1 PM ET close). Saturday's review
  re-checks #27 before #29 goes to C, and should add backlog ideas (only #21, a weak lead, is left). Mon Dec 28 E:
  check the watch triggers above.

## 2026-12-23 (auditor, 1:51 PT)
- All clean, nothing for C to decide. One trade today: D's breakout LONG 27 SPY at 732.35 (the 12:30 ET bar closed
  over the first-hour high 731.55), flattened at 3:45 PM ET at 733.47 = +$30.34 (D $4,756.51; breakout 12 trades,
  PF 1.09). Rules followed; ledger = Alpaca; cash $99,390.27 = ledger exactly.
- SPY closed at 734.44, OVER its 200-day (732.49) for the first time since C/CW started: C and CW can trade SPY again
  if RSI(2) drops under 10 while SPY stays above (today 85.7). XLV also above. No RSI(2) signal anywhere; IBS 0.81-0.97
  (nothing under 0.2); no E plan. All jobs ran (36/36 D Wild).
- Dec 22 #27 downtrend study re-checked: reproduces exactly; holds on 9 sector ETFs it never used (IBS pick median PF
  1.97, 9 of 9; RSI pick 1.68, 7 of 9). Caveat added to the results file: 2017-26 was already seen by the IBS and
  RSI(2) rule families, so it is unseen only for the downtrend split.
- Next: Thu Dec 24 (1 PM ET close) auditor confirms D's breakout flattens at the 17:45 UTC check and the trader acts
  in its 17:20/17:40 UTC slot. Yahoo's 2-year chart had an empty Dec 22 row today: anyone recomputing from Yahoo should
  check for missing days (the repo's data/ files come from Alpaca and are fine).

## 2026-12-22 (evening research, 4:45 PT)
- Market: S&P 500 -0.42% to 7,318.07, Nasdaq -1.08% to 24,745.98, Dow -0.04% to 49,781.23, Russell -0.7% to 2,676.87
  (ETF closes agree: SPY 728.70 -0.38%, QQQ 669.19 -1.30%, IWM 265.58 -0.75%): the 4-day win streak ended. Why: the House
  passed a chip export-control bill 331-0 (to Trump's desk; China threatens to retaliate), chip index -4.6%; NVDA -4.6% to
  134.93, also on S&P Global cutting its credit rating to AA- (governance, export-control probe); consumer confidence fell
  much more than expected (figure not found; consensus ~101.5-101.8, prior 103.3); Brent +3.7% to $93.90 (tanker
  attacks), 10-yr ~5.0%. SPY made a hammer (low 724.55, closed at 92% of range) still under its 200-day (732.17) and
  50-day (737.81), over its 20-day (718.50). IWM closed back under all three averages (20-day 267.79).
  Wed Dec 23 8:30 ET: Nov PCE (headline flat m/m expected, core +0.2%), income +0.3%, Q3 GDP final 4.3%, durables -0.5%;
  10:00 new home sales (655K). Claims Thu 8:30. Thu closes 1 PM ET, Fri closed. No E-universe earnings.
- E: NO trade for Wed Dec 23 (plans/E.json empty; E holds nothing; Alpaca flat, no open orders; no E trade closed since
  Dec 18, so no new lesson). Neither watch trigger fired (bull: SPY close over its 50-day; bear: close under its 20-day).
  The bear setups fight the base rates: late December 2006-2025, SPY was higher 20 trading days later in 70% of years
  (IWM 60%); after a 5-day +2% bounce that stays under all three averages, IWM was higher 20 days later 62% of 77 times.
  E needs ~57% right. NVDA's bear case lines up (news, falling averages, failed at 145.93 on Dec 21, gap down today) but
  its daily range is 6.7%: an invalidation over 145.93 is only ~1.2 days of range away (Dec 17 lesson: give room), chip
  headlines flip daily (Dec 17 +11.75%), and PCE lands before the executor's first check. AMZN/META are the strong charts
  (over all averages) but RSI(2) 98 and the executor can't buy them. Watch: bull = SPY closes over 737.81 -> SPY call
  debit; bear = SPY closes under 718.50 -> IWM put debit; NVDA bear only if it closes back into the Dec 17 gap (< 130.35).
- D ($4,726.17, -5.5%, flat): breakout 11 / 5 wins / -$1.30 (PF 1.00; was 1.24 before today's -$66.42 stop on a narrow
  0.4% first-hour range); IBS 4 / 2 / -$55.53 (0.46); dip 3 / 0 / -$217. No part at 15 trades yet. Nothing broken
  (auditor: ledger = Alpaca). #27 below says IBS's downtrend half is its best half: keep as is.
- Research: BACKLOG #27 (downtrend mode in shares) PASS, candidate only (results/2026-12-22-downtrend.md; lab/downtrend.py;
  4 new tests, 121 pass; daily data only). 18 versions, picked on 2006-16 under the 200-day at doubled cost (0.02%).
  IBS < 0.2 (7-day max): unseen 2017-26 median PF 2.31, 4/4 tickers, 8/8 nearby, 329 trades, ~$21 a $2,500 trade; D's
  live IBS rule earns +0.81% a trade under the 200-day vs +0.16% above (PF 2.43 vs 1.37). RSI(2) < 15 (10-day max):
  1.53, 4/4, 8/8, but 2017-21 only 1.12 and 1.33 without its best 5 trades. Shares only; options under the 200-day still
  fail (#3). New proposal #29 (C decides after re-checks): a D share part that buys C's RSI(2) signal under the 200-day.
- Next: Wed E executor has nothing to do. Thu Dec 24 (1 PM ET close): auditor confirms D's breakout flattens at the
  17:45 UTC check. Saturday's review re-checks #27 (other tickers, 3:30 PM decision prices, overlap with IBS) before #29
  goes to C. Next evening idea: #28 (B/D dip spreads only above the 200-day; saved trades, no new data).

## 2026-12-22 (auditor, 1:51 PT)
- All clean, nothing for C to decide. One trade today: D's breakout SHORT 27 SPY at 724.85 (11:30 ET bar closed under
  the first-hour low 725.895), stopped at 727.31 = -$66.42 (D $4,726.17; breakout now 11 trades, PF 1.00). Rules
  followed; ledger = Alpaca. The paper stop filled 7 cents better than its trigger (+$1.89): a real stop would not.
- No RSI(2) signal anywhere (at the run or the close), no IBS under 0.2 (SPY 0.56, QQQ 0.44, IWM 0.23, DIA 0.47 =
  the report), no E plan. Account flat, cash $99,360.35 = ledger exactly, no open orders. All jobs ran (36/36 D Wild).
- Dec 21 #26 timing study re-checked: no look-ahead, stored option bars match Alpaca, headline PFs reproduce, holds
  without the best trade. One half-day exit priced at the close (negligible).
- Next: Thu Dec 24 (1 PM ET close) auditor confirms D's breakout flattens at the 17:45 UTC check and the trader acts
  in its 17:20/17:40 UTC slot.

## 2026-12-21 (evening research, 4:45 PT)
- Market: S&P 500 +0.66% to 7,349.16, Nasdaq +0.52% to 25,017.28, Dow +0.45% to 49,799.83, Russell +0.32% to 2,695.66:
  a 4th straight gain (S&P +6% since last Tuesday) on year-end/"Santa rally" buying, muted by AI worries, the 10-yr
  back over 5% (5.02%) and Brent $90.61. Big tech gapped up and faded: MSFT, META, GOOGL, NVDA, TSLA closed at 2-22%
  of their day's range. SPY 731.48 closed 0.40 under its 200-day (731.88; high 733.45) and under its 50-day (738.74).
  Tue Dec 22: consumer confidence + Richmond Fed 10:00 ET, 20-yr auction; Wed 8:30 PCE (core +0.2% m/m expected),
  GDP Q3 (4.3%), durables; Thu closes 1 PM ET; Fri closed. No E-universe earnings. Fed at 4.00-4.25%, next Jan 26-27.
- E: NO trade for Tue Dec 22 (plans/E.json empty; E holds nothing; no E trade closed since Dec 18, so no new lesson).
  Neither watch trigger from Dec 18 fired: SPY did not close over its 200-day (bull) nor back under its 20-day ~718
  (bear). RSI(2) 85-97 on all ten names = chasing; the bear hints (big-tech fades, 10-yr > 5%, oil) fight a 4-day win
  streak and the Santa window; PCE Wednesday. The cleanest charts (AMZN, META over all three averages) are names the
  executor can't buy under its natural-cost rule. Watch: bull = SPY closes over its 50-day 738.74 and a pullback holds
  the 200-day -> SPY call debit; bear = SPY fails here and closes under its 20-day (~718) -> IWM/QQQ put debit.
- D ($4,792.59, -4.1%, flat, no trades today): breakout 10 / 5 wins / +$65.12 (PF 1.24) = the working part; IBS 4 / 2 /
  -$55.53 (0.46); dip 3 / 0 / -$217 = the drag. 17 closed, no part at 15 yet. Nothing broken, no proposal.
- Research: BACKLOG #26 (C and CW priced ~30 min before the close) PASS on timing (results/2026-12-21-c-late.md;
  lab/c_late.py; 4 new tests, 117 pass; 46,717 30-min option bars fetched through the Alpaca connector, no new
  Actions job; 10,955 kept in data/options/c_late_put_bars30.csv). 4 versions, nothing tuned. All 81 trades, doubled
  cost: C close 1.93 -> 3:30 PM 2.74 (3:00 PM 2.05); CW 3.28 -> 2.64 (2.28). Timing vs close: C +$6 ±$8 a trade, CW
  -$9 ±$11 = noise. Both periods pass (C 3:30: 2024-25 1.93, 2026 6.78; CW 4.50 / 5.75). The real finding: at the live
  fill cost so far ($32 a round trip = $0.16/leg) C is near break-even (3:30 1.06, close 0.76, 2024-25 0.80) while CW
  keeps 1.64 (2024-25 2.59). No rule change; info for #18 (patient orders) and for C/CW's first live fills.
- Next: Tue E executor has nothing to do. Next evening idea: #27 (downtrend mode in shares, daily data only), then #28.
  Thu Dec 24 auditor: D's breakout flattens at the 17:45 UTC check.

## 2026-12-21 (auditor, 1:51 PT)
- All clean, nothing for C to decide. No orders anywhere today: no signals (RSI(2) 85-96 on all 7 tickers, only XLV
  above its 200-day), no D breakout (every hourly close stayed inside 728.71-733.45), no IBS under 0.2, no E plan.
  Closes: SPY 731.48 (0.40 under its 200-day), QQQ 677.99, IWM 267.59, DIA 497.38, XLK 168.59, XLV 178.06, XLI 166.75.
- QQQ, XLK, XLV, XLI went ex-dividend today: the trader's numbers are right (they match Yahoo once the dividend is taken out).
- Account flat: cash = equity $99,426.77, ledger = Alpaca, all jobs ran (36/36 D Wild checks).
- New low item: morning numbers have shown "VIX n/a" every day (same Yahoo block as data/vix_daily.csv); display only.
- Extra check on the weekly review's C2 verdict: profitable on each of its 4 ETFs alone at 3:30 PM prices, but 2026 is
  weak (PF 1.14 doubled, 0.87 at $0.09 a leg). "Keep on watch" stands.
- Next: Thu Dec 24 auditor confirms D's breakout flattens at the 17:45 UTC check (1 PM ET close).

## 2026-12-19 (weekly review, Sat 10:13 PT)
- results/2026-12-19-weekly-review.md. Scoreboard since Dec 4 (account flat, after fees): B $4,772.13 (-4.56%, 4 closed,
  0 wins), C $5,000, C2 $5,000, CW $10,000 (no signals: everything under its 200-day except XLV), D $4,788.16 (-4.24%:
  dip 0/3 -$217, breakout 5/10 +$65.12 PF 1.24, IBS 2/4 -$55.53), E $4,888.70 (-2.23%, QQQ -$111). Total $34,448.99
  (-$551.01, -1.57%; +$0.13 on the week). 22 closed trades: too few. Cash = ledger - $5.82 fees, exact; ledger = Alpaca.
- Fills: 16 spread fills $258 vs first mid; 8 round trips avg $32.25 (B $40, D dip $5, E $83) = paper cost level.
- C2 (lab/weekly_dec19.py): priced at 3:30 PM ET (live timing) PF 1.50 doubled / 1.19 at $0.09 / 0.92 paper (close
  1.76 / 1.39 / 1.06 on the same 75); 2026 1.14 doubled. 49 of 77 trades on C's days; C+CW+C2 worst month -$1,787 on
  $20,000. Verdict keep on watch (retire test unchanged; expect it to trip at the lab's live fill costs).
- CW: the 6 missing deep puts priced with a skew model (their neighbors never traded either): PF 3.28 doubled (2.84
  with modeled exits), 2024-25 1.95-2.30, paper 2.23-2.54. Deep put: no trade on 7% of entry days. Verdict keep.
- IBS: 4 closed, SPY skipped 8 of 10 days for the breakout (cost about 1 entry). B probation: cost test can no longer be
  passed ($160 spent on 4 round trips) -> proposal: retire B. All 5 ideas this week failed: nothing to confirm.
- Clock: every weekday job ran; 179/180 D Wild checks (Fri 20:00 UTC network blip). Data: XLK/XLV/XLI, SPY 1h appended,
  SPY 15m replaced, VIX verified (= Yahoo). 113 tests pass.
- BACKLOG: new #26 C/CW at 3:30 PM (1), #27 downtrend mode in shares (1), #28 B/D dips above the 200-day (2).
- Next: holiday week (Thu Dec 24 closes 1 PM ET, Fri closed; Dec 24/31 expirations have scattered strikes). Evening
  research: #26 (needs a read-only Actions fetch) or #27 (daily data only, fastest). C decides on retiring B.

## 2026-12-18 (evening research, 4:45 PT)
- Market: S&P 500 +1.5% to 7,301.33 (best 3-day run since April 2025; week +3.3%), Nasdaq +1.9% to 24,888.18 (week +5.5%),
  Dow +1.2% to 49,574.63, Russell +0.7% to 2,687.17; VIX 17.39 (-14.7%), 10-yr 4.98%. Why: strong earnings (Oracle, Jabil,
  Carnival +6.5%, Darden +6%), chips held Thursday's jump (NVDA +2.5% after +11.8%), BoJ hiked to 1.50% as expected,
  Michigan inflation expectations eased; Micron -6.2% (NAND demand warning) and Nike -6.6% lagged.
  Levels: SPY 727.39 sits 0.6% under its 200-day (731.55) and under its 50-day (739.63); QQQ 677.90 = its 50-day (678.13),
  1.2% under its 200-day; IWM 266.81 at its 20-day, 4.1% under its 200-day. RSI(2) 88-97 on all ten E names.
  Next week (holiday): Mon no US data; Tue consumer confidence 10:00 ET; Wed 8:30 PCE (core 3.3% y/y, 0.2% m/m expected),
  Q3 GDP final, durables, claims; Thu Dec 24 closes 1 PM ET; Fri closed. A Jan 27 Fed hike is priced ~80%.
  For the bots: a SPY close over 731.55 would let C/CW signal on SPY again (still needs RSI(2) < 10); VIX 17 means
  thinner credits. Dec 24: D's breakout has one in-window check before the 1 PM close (17:45 UTC, 15 min left).
- E: NO trade for Mon Dec 21 (plans/E.json empty, close_ids empty; E holds nothing). News turned up (3-day rally, VIX 17)
  but the 50/200-day trend is still down and SPY/QQQ closed right at those lines with RSI(2) 92-95: a 45-day call spread
  here chases, a put spread fights the news and the holiday week. History: after rallies like this (SPY 0-3% under its
  200-day and under its 50-day, +3% in 3 days, RSI(2) > 90; 2006-2026, de-clustered) SPY was higher 20 days later 2 of
  4 times, QQQ 3 of 5: a coin flip, and E needs ~57%. Watch: bear = SPY fails at 731-740 and closes back under its
  20-day (~716) -> IWM put debit (fits the cap); bull = SPY closes over its 200-day and a pullback holds it -> SPY/QQQ call debit.
  First closed E trade's lesson written (QQQ -$111): use close_ids to bank a winner when the research's own evidence
  turns ("too late to open" applied to the open +42% trade on Dec 15 too).
- D ($4,792.59, -4.1%, flat): breakout 10 trades, 5 wins, +$65.12 (PF 1.24) = the part that works; IBS 4 / 2 wins / -$55.53
  (PF 0.46); dip 3 / 0 wins / -$217 = the drag. 17 closed trades, no part has 15 yet. Nothing broken, no proposal.
- Research: BACKLOG #13 (D's dip on SPY+QQQ only) FAILED (results/2026-12-18-d-dip-tickers.md; lab/d_dip_tickers.py;
  4 new tests, 113 pass; 9,240 new option bars in data/options/ddip_put_bars.csv). 23 versions. Ticker set picked on
  Feb 2024-Dec 2025 at doubled cost = QQQ alone (PF 1.12): unseen 2026 PF 1.63 on 24 trades, but only 3 of 8 nearby
  settings profitable; SPY+QQQ: build 1.01, unseen 1.38, nearby 1 of 8. 2026 was good for 13 of 15 sets (all four 1.30),
  so trimming tickers adds little; shares 2006-16 are profitable on all four tickers. Keep D's dip as is.
- Data: data/vix_daily.csv was stuck at Dec 11 (Yahoo blocks GitHub; no VIX fallback): appended Dec 14-18 by hand.
  optreal doesn't cap a spread's exit at its width (11 of 2,703 trades); the new study does. Both in AUDIT_LOG (low).
- Next: Mon nothing for E's executor. Tomorrow's weekly review: the backlog has no testable idea left (#18 waits on C,
  #21 on more live B/D trades), so it should add ideas. Auditor Dec 24: check D's breakout flattens at 17:45 UTC.

## 2026-12-18 (auditor, 1:51 PT)
- All trades, fills, ledger rows, positions and jobs check out; nothing for C to decide. SPY +1.1%, QQQ +1.6% (closed at
  its high, 677.90). Closes: SPY 727.39, QQQ 677.90, IWM 266.81, DIA 495.34, XLK 168.27, XLV 178.04, XLI 165.98.
- E closed its QQQ 669/663 put spread at 10:16 ET for 2.40 (paid 3.51) = -$111. Good call by the research: QQQ then
  closed over the 677 invalidation and the spread ended the day at mid 1.90, so waiting would have cost $50-75 more.
- D +$5.58, $4,792.59, flat: breakout long 18 SPY 726.49 -> 726.80 at the end of the day (5 wins of 10, PF 1.24).
  No IBS buy (nothing under 0.2), no dip signal. B, C, C2, CW: no signals, no positions. Account holds nothing.
- SPY and DIA went ex-dividend today. The trader's numbers are right; the Yahoo-based check reads a little off until
  Yahoo applies the dividend (no decision was close).
- Low, open: GitHub's runners lost their network for two clock ticks (20:00, 20:05 UTC), so D Wild's 3:00 PM ET check
  never ran. No effect (stop and target were working at Alpaca).
- Next: Monday's evening research writes E's QQQ lesson (-$111). The 12:38 Claude backup again took under a minute
  with nothing due; it has still not been tested on a B or C signal day.

## 2026-12-17 (evening research, 4:45 PT)
- Market: S&P 500 +3.19% to 7,196.60 (2nd-best day of 2026), Nasdaq +4.14% to 24,420.18, Dow +2.21% (+1,057) to 48,973.79,
  Russell +2.34% to 2,667.86; VIX 20.38 (-14%), 10-yr ~4.97% (+8 bp). Why: chip/AI rebound (chip index +8.65%, NVDA +11.75%
  to 137.77 after Lutnick's export-control testimony, AMD +11.6%), jobless claims 181K vs 195K; ECB hiked, BoE held; Philly
  Fed 2.3 vs 10 and housing starts 1.19M vs 1.25M were soft. After hours Micron -5-6% despite a record $63.6B quarter;
  QQQ ~663.5. A bounce into resistance, no trend change yet: SPY at its 20-day (717.51), 2.0% under its 200-day; QQQ 3.2%
  over its 20-day, 2.7% under its 200-day; IWM still under its 20-day. RSI(2) 84-92 on all three.
  Fri Dec 18: BoJ (hike to 1.5% expected), quarterly options expiration + S&P/Nasdaq-100 rebalance at the close, Fed's
  Bowman on a panel; no US data, none of E's stocks report.
- E: CLOSE QQQ Jan 22 669/663 put debit (plans/E.json close_ids res-QQQ-20261208-open; no new idea for Fri). Mid 3.08 vs
  3.51 paid (-12%), natural 2.65. Its momentum pillars (falling 20-day, gap-downs, chip selloff) all flipped today and the
  677 invalidation is 1.4% away (QQQ traded 1.4%+ higher within 15 days in 87% of under-200-day closes since 2006).
  No new idea: news turned up while the 50/200-day trend is down, triple witching + BoJ. Process note in E_LESSONS.
- D ($4,787.01, -4.3%, flat): breakout 4/9 +$59.54 (PF 1.22; +$62 today, 3 good days in a row), IBS 2/4 -$55.53 (PF 0.46),
  dip 0/3 -$217.00. Breakout is the part working; dip is the drag. 16 closed trades, no part has 15. Nothing broken,
  no proposal (tonight's #9 test says to expect about break-even from breakouts over many trades).
- Research: BACKLOG #9 (opening range breakout + VWAP/volume filters) FAILED (results/2026-12-17-orb-vwap.md; lab/orb_vwap.py;
  9 new tests, 109 pass; read-only job research-orb.yml, ~6 min). 24 versions on SPY 5-min bars 2016-26: all 24 lose on
  2016-21 at doubled cost (before costs best PF 1.012). Picked 15-min range + VWAP, hold to close: unseen PF 0.99 doubled,
  nearby 3 of 6 profitable. Before costs 2022-26 shows +4 bp a trade on every version, exactly the doubled cost.
  No same-day edge left on the list for C's prop account.
- Slip: adding a 5-minute fetch to lab/scalper.py re-ran the old research-scalper job (it runs when that file changes);
  it re-wrote the Dec 10 scalper results with 5 more days (verdict unchanged, unseen PF 0.777 vs 0.77). Restored the
  Dec 10 files; AUDIT_LOG note.
- Next: Fri E's QQQ close fills at the first E check; add its lesson (P/L) Monday. Watch for a SPY/IWM stall at the
  200-day (733.66 / 278.20) or 50-day as a fresh bear setup; IWM fits E's cap best. Next evening idea: #18 if C OKs it;
  otherwise #21 needs more live B/D trades, so the backlog is nearly empty: the weekly review should add ideas.

## 2026-12-17 (auditor, 1:51 PT)
- All trades, fills, ledger rows, positions and jobs check out; nothing for C to decide. Big up day (SPY +3.3%, QQQ +4.5%).
  Closes: SPY 719.14, QQQ 667.39, IWM 264.92, DIA 490.23, XLK 165.48, XLV 177.80, XLI 163.64.
- D +$62.01, $4,787.01, flat: breakout long 25 SPY 714.75 -> 717.23, closed at the end of the day (4 wins of 9, PF 1.22).
  No IBS buy (everything closed near its high), no dip signal. B, C, C2, CW: no signals, no positions.
- E's QQQ 669/663 put spread fell to mid 3.08 (-12%, was +9%). No exit due: stop 1.76, invalidation 677 (QQQ is 9.6 points away).
- Research: #12 (failed) reproduces exactly. Roll weeks and evaluation rules re-checked: verdict stays FAIL. One label fixed, note added.
- Low, open: the 12:38 Claude backup finished in 42 seconds. Nothing was due, but the next auditor should check it really works.
- Next: evening research must re-judge E's QQQ thesis. QQQ closed well over its 20-day average (646.30 on Wednesday), the
  "first crack" named last night. Friday is the third Friday of December, when SPY and DIA went ex-dividend last year (Dec 19);
  Alpaca lists no date yet, so trust the trader's report over a Yahoo-based recompute.

## 2026-12-16 (evening research, 4:44 PT)
- Market: S&P 500 +1.17% to 6,974.08, Nasdaq +1.48% to 23,448.50, Dow +0.43% to 47,916.42 (ends a 5-day slide), Russell
  +0.82% to 2,606.77; VIX 23.77 (from 25.40), 10-yr ~4.90% (+6 bp). Why: chips +6% (NVDA +3.4% to 123.28 after a new low of
  118.25, AMD +9.3%, Micron +7.9%) on China's readout that the US will export more chips (no US decision seen) and an
  Apple-Micron supply deal (~$8.5B); retail sales flat as expected. A bounce, no trend change: SPY 5.3%, QQQ 6.9%,
  IWM 7.7% under their 200-day averages.
  Thu Dec 17: BoE 7:00 and ECB 8:15 ET (hikes expected), jobless claims (195K), Philly Fed (11.8) and housing starts 8:30,
  Lutnick's chip-export hearing 9:00, Micron (options priced 9-14%) and Nike after the close. Fri: BoJ, triple witching.
  None of E's 7 stocks report this week.
- E: NO new idea for Thu Dec 17 (plans/E.json empty), keeps QQQ Jan 22 669/663 put debit: mid 3.83 vs 3.51 paid (+9%), thesis intact
  (under all three averages, 677 invalidation 6.0% away; a close over the 20-day 646.30 would be the first crack).
  Why none: news turned up for a day while the trend is down, and nothing bounced to resistance. No E trade closed.
- D ($4,725.00, -5.5%; flat): breakout 3/8 -$2 (PF 0.99, today +$138), IBS 2/4 -$56 (PF 0.46, today +$47), dip 0/3 -$217.
  Best day so far; breakout and IBS were the parts that worked, dip is the drag. 15 closed trades in total, no part has 15.
  Nothing broken, no proposal.
- Research: #18 needs C's OK and #21 more live trades, so BACKLOG #12 (futures for C's prop account): FAIL for the prop account
  (results/2026-12-16-futures.md; lab/futures.py; 5 new tests, 100 pass). 10 versions on ES/NQ/RTY/YM daily bars 2007-2026. The
  account must be flat by 4:45 PM ET. Picked on 2007-16: IBS dip, 6 PM reopen to next 4 PM close: unseen median PF 1.18
  at doubled cost, but no better than random days on 3 of 4 markets, ~1.03 without Monday sessions (shaky Yahoo opens),
  and it passes the evaluation replay 21% of the time with 1 MES vs 24% for luck. Multi-day IBS passes (PF 1.50, 36/36
  nearby) but it is #5 again and not allowed there.
- Auditor: two things to re-check in #12: the roll-week exclusion (in_roll) and the evaluation replay rules.
- Next: Thu E's QQQ spread into Micron; Fri possible QQQ dip signal again. Next evening idea: #18 if C OKs it, else #9 (opening range
  + VWAP/volume, the last same-day idea; also the only kind that fits the prop account). Needs minute bars: keep the
  Actions job small.

## 2026-12-16 (auditor, 1:51 PT)
- All trades, fills, ledger rows, positions and jobs check out; nothing for C to decide. Closes: SPY 696.15,
  QQQ 638.94, IWM 258.54, DIA 479.43, XLK 156.54, XLV 176.34, XLI 160.12.
- D +$156.05 today, $4,725.00: breakout long 28 SPY hit its target (+$138.00, 3rd win of 8), IBS sold QQQ +$31.62 and
  IWM +$15.43 (its first wins), the IWM 257/252 dip spread closed on its exit day at 1.24 (-$29; dip 0 of 3). D is flat.
- B, C, C2, CW: no signals, no positions. E holds QQQ 669/663: mid 3.83 (+9%, was +42% Tuesday), no exit due.
- Low, FIXED: GitHub's late timer ran Morning numbers at 10:37 PM and 1:47 PM PT with old numbers; the script now
  skips those. Nothing had reached the phone (no NTFY_TOPIC). 1 new test, 95 pass.
- Low, known: IBS sold at 0.99 / 0.96 at the run, but the close came in at 0.79 / 0.78 (the research would have held).
- Research: #22 (failed) reproduces exactly from its saved data; no pass to re-check.
- Next: Thu D's QQQ rule trade ends (no position), so QQQ can signal again from Friday. SPY/DIA/QQQ ex-dividend days are close
  (Alpaca lists no dates yet): trust the trader's report on those days.

## 2026-12-15 (evening research, 4:44 PT)
- Market: S&P 500 -1.30% to 6,893.46 (~11% under its Oct 6 record), Nasdaq -0.87% to 23,106.43, Dow -1.62% to
  47,713.51, Russell -1.34% to 2,585.55; VIX 25.40 (+3%), 10-yr 4.84%. Dow and Nasdaq are now down for 2026.
  Why: core PPI +0.4% vs +0.2% expected (headline -0.1%), so a January Fed hike is priced ~80%; NVDA -3.6% to a 52-week
  low 119.22 (Reuters: some China chips halted); AI-financing worries again, Oracle's +9.9% did not spread. Volatility
  up a little, no trend change: SPY 6.1%, QQQ 8.6%, IWM 7.8% under their 200-day, all closed at 1-3% of the range.
  Wed Dec 16: retail sales 8:30 ET (forecast 0.0%), industrial production 9:15, flash PMIs 9:45, Fed's Bowman 9:00;
  Lennar after the close. Thu: Micron + Nike after the close, BoE/ECB. Fri: BoJ, quarterly options expiration.
  None of E's 7 stocks report before late January.
- E: NO new idea for Wed Dec 16 (plans/E.json empty), keeps QQQ Jan 22 669/663 put debit: mid 5.00 vs 3.51 paid (+42%),
  natural 4.20 (+20%), thesis intact (677 invalidation 8.1% away), close_ids empty. News and trend are bearish but
  the levels are not: SPY, IWM and GOOGL sit 0.2-0.5% above their November or 52-week lows at RSI(2) 3.6 / 2.1 / 0.7, and after
  closes like that (2007-2026) SPY was lower 20 days later only 28% of the time, IWM 35%. No E trade closed today.
- D ($4,568.95 closed P/L, -8.6%; ~$4,479 with open trades at the closing marks): dip 0/2 -$188 (IWM 257/252 open,
  ~-$69, exits Wed), breakout 2/7 -$140 (PF 0.48, today +$16.80), IBS 0/2 -$103 (3 QQQ ~-$13, 9 IWM ~-$9 open).
  No part is working yet; 11 closed trades, none near the 15 per part needed to judge. Nothing broken, no proposal.
- Research: #18 needs C's OK and #21 needs more live trades, so BACKLOG #22 was next. E spread shape: FAIL
  (results/2026-12-15-e-shape.md; lab/e_shape.py; 4 new tests; read-only job research-shape.yml). 10 versions, same
  weekly entries for each, 140 weeks, real option trades turned into one volatility curve a day. 0.50 delta won on
  2024-25 (PF 0.96 vs live 0.91 at doubled cost) and lost on unseen 2026 (0.83 vs 0.99); 0 of 4 checks beat the live
  shape. Break-even hit rate at live fill costs: 57% (live shape) to 60%. Keep the shape. 94 tests pass.
- Next: Wed watch E's +50% exit (mid 5.27) and D's IWM spread exit. Next evening idea: #18 if C OKs it, else #12 or #9.
  A long Actions fetch (95 min) ate most of tonight: next time fetch fewer tickers or split it in two.

## 2026-12-15 (auditor, 1:51 PT)
- All trades, fills, ledger rows, positions and jobs check out; nothing for C to decide. Closes: SPY 688.57,
  QQQ 626.53, IWM 256.57, DIA 477.56, XLK 152.00, XLV 175.89, XLI 159.19.
- B closed both spreads on time (-$9, -$83): 4 closed, 0 wins, -$227, $4,773. D: breakout +$16.80, IBS bought
  3 QQQ + 9 IWM, D $4,568.95 closed P/L (open IWM spread about -$69 at the closing mid). C, C2, CW: no signals.
- E's QQQ spread: no take-profit today; the lopsided quotes from Monday are gone (mid 5.00 = +42%, exit at 5.27).
- Low, FIXED: `lab.rsi2 state` counted a dividend as a price drop on ex-dividend days (IWM today: RSI 2.23 vs the
  right 2.73). The GitHub trader was right and no decision changed. Morning numbers now show the real close on those
  days too. 3 new tests, 90 pass.
- Next: Wed Dec 16 D's IWM spread exits (257/252). Ex-dividend days are coming (last December: SPY Dec 19, DIA Dec 19,
  QQQ Dec 22): on those days trust the trader's report over a Yahoo-based recompute.

## 2026-12-15 (close check backup, 12:38 PT)
- Nothing to place. The 12:20 script trader had already closed both B spreads on their exit day: QQQ 613/608 at 1.21
  debit (-$9), SPY 685/680 at 1.75 debit (-$83). Alpaca fills, positions and ledger agree. B flat: 4 closed, 0 wins,
  -$227, virtual $4,773. C flat, $5,000. No A or orb orders.
- Live 12:38 PT: SPY 692.01 RSI(2) 4.58, QQQ 631.05 RSI(2) 23.32, IWM 257.39 RSI(2) 2.07. All three under their 200-day,
  so no classic entry; loose SPY and QQQ are under 25 but there is no same-day re-entry on an exit day.
- First live use of the Dec 9 exit retries: the SPY close sat unfilled at natural 1.60, and the third extra try
  (id lps-SPY-20261215-close-r5) filled at 1.75. That was the condition in HANDOFF (Dec 9) for keeping this 12:38
  backup on; turning it off is C's call.
- Next: B can take a new loose signal from tomorrow's close.

## 2026-12-14 (evening research, 4:45 PT)
- Market: S&P 500 -1.2% to 6,984.58 (back in a correction, 10.7% under its Oct 6 record), Nasdaq -1.2% to 23,308.75,
  Dow -1.0% to 48,499.55, Russell -0.97% to 2,620.58; VIX 24.61 (+1.36), 10-yr 4.86%. A ~1% morning gain faded to the
  lows: banks on more-hikes worries (Fed hiked last week; Musalem: more to come; JPM -2.9%), AI chips gave up gains
  (Broadcom +4.4% -> -0.8%, Micron +6.6% -> -2.3%). Oracle beat after the bell (+3-4% late). SPY 697.43, QQQ 631.80,
  IWM 260.92 closed at 0-1% of the day's range, SPY/QQQ bear engulfing; all still 5-8% under their 200-day (no trend
  change). Tue Dec 15: PPI + Empire State (Anthropic lock-up ends); Wed retail sales; Thu Micron; Fri quad witching.
- E: keeps QQQ Jan 22 669/663 put debit (thesis intact; 677 invalidation 7.2% away). Mid 5.67 (+62%) is inflated by
  a 2.95-wide quote on the 669 leg (natural 3.52 = break-even): Tuesday's 10:10 ET check may fire the take-profit on
  it and walk the close toward natural (auditor's proposal: price floor, C decides). NO new idea for Tue Dec 15
  (plans/E.json empty): only the bear side lines up and E already holds it; NVDA (new 52-week low 123.54, closed at
  1% of range, 10-Q control/export problems) would be Jan 29 135/130 puts at ~$389 natural for at most $111 (IV ~60%,
  +50% exit above the width, impossible); SPY/IWM/GOOGL sit 1.5-1.8% above support with RSI(2) 8.0/4.8/1.5.
  E_LESSONS note added (no E trade closed).
- D ($4,552.15, -9.0%; floor $4,000 is $552 away, ~7 days at the -$75/day pace so far): dip 0/2 -$188, breakout
  1/6 -$157 (PF 0.42), IBS 0/2 -$103; open IWM Dec 24 257/252 spread ~-$28. No part is working yet, but 10 closed
  trades say nothing (bench rule needs 15 per part). Nothing broken besides the IBS cap bug the auditor fixed today.
  No new rule proposal.
- Research: BACKLOG #25 thin-strike guard FAILED (results/2026-12-14-strike-guard.md; lab/strike_guard.py; 16,503
  daily option bars fetched by the new read-only job research-guard.yml into data/options/guard_put_bars.csv).
  828 signals 2024-26; the model pair had no trade on 10% of B/C/D signals, 48% of C2's, 76% on 5 extra sector ETFs.
  6 versions ($1/$2/$3 away x tie lower/higher): every one loses on the trades it adds in 2024-25 (doubled-cost PF
  0.61-0.82, 42-80 trades); 2026 0.87-2.12 (noise; best all-years 1.08 on 117). Moving a strike $1 by itself is
  noise (87 pairs, flips by period). Keep skipping untradable pairs; supports C2's retire test. 87 tests pass.
- Next: Tue watch E's 10:10 ET take-profit check, B's SPY/QQQ exits, first IBS buys after the cap fix. Next evening
  idea: #18 (patient orders) if C OKs it, else #12 (MES futures) or #9. research-guard.yml joins the research jobs
  to delete after the weekly review.

## 2026-12-14 (auditor, 1:51 PT)
- Closes (Yahoo): SPY 697.43, QQQ 631.80, IWM 260.92, DIA 485.31, XLK 153.19, XLV 178.40, XLI 162.15; everything
  closed at its low. Trader's signal calls = recomputed RSI(2) at its live prices. No classic trade anywhere
  (all under their 200-day except XLV, still in C2's Dec 10 rule trade), so C, C2, CW correctly did nothing.
- D: breakout short 15 SPY -$10.99; IBS max-hold sells QQQ -$20.41, IWM -$82.17; D $4,552.15. B (exit Tue) and
  D's IWM spread (exit Wed) held; E holds QQQ. No A orders, no open orders, positions match. Ledger = Alpaca fills.
- Medium, FIXED: after selling QQQ and IWM, the trader skipped a DIA IBS buy (0.17) as "2 positions already open"
  while 0 were open (the cap counted the shares it had just sold). Code fixed, new self-check for it, 2 new tests,
  87 pass. Ledger text "sell 3.0 QQQ" -> "sell 3 QQQ" (and IWM); no price or P/L change.
- Low: (1) the IBS research re-enters on an exit day when IBS is still under 0.2, the trader doesn't: 10-year check
  says it barely matters (PF within +-0.08); C's call. (2) D's QQQ dip signal appeared only at the close (31.8 at the
  run, 25.1 at the bell): rule path now counts it, no trade this week. (3) E's QQQ spread shows +62% on lopsided
  after-hours quotes (model ~+25%): Tuesday's 10:10 ET check may take profit on an inflated mid and then sell near
  natural. Proposal: take-profit closes get a price floor (C2 too).
- Next: Tue B exits SPY/QQQ (watch the exit retries), DIA/QQQ/IWM IBS buys if still under 0.2 (first use of the fix),
  E's take-profit check at 10:10 ET.

## 2026-12-12 (weekly review, Sat 10:13 PT)
- results/2026-12-12-weekly-review.md. Scoreboard since Dec 4 (marks at Friday's closing quote mids, after fees):
  B $4,880.31 (-2.39%, 2 closed, 0 wins), C $5,000, C2 $5,000, CW $10,000 (no trades: SPY/QQQ/IWM/DIA/XLK/XLI under
  their 200-day; C2's XLV signal unfilled), D $4,585.24 (-8.30%: dip 0/2 -$188, breakout 1/5 -$146.28 PF 0.44, IBS 2
  open -$77.13), E $4,983.32 (-0.33%, QQQ put debit open). Total $34,448.86 (-$551.14, -1.57%). 9 closed trades: far
  too few to judge anything.
- Fills: 12 spread fills cost $154 vs first-try mid; 4 closed round trips avg $26.75 = the backtests' "paper" cost
  level (4x "real"). B probation: 2 of 10 trades, $49 per round trip, PF 0: failing both tests so far, too early.
- Robustness (lab/weekly_dec12.py): CW CONFIRMED ($7, $8, $10, 0.40-delta $10 all PF > 2.3 at doubled cost with the
  cautious fill-in, 1.19-2.29 harsh; edge concentrated in 2026). C2 ON WATCH: $0.09/leg PF 1.18 (1.47 with TP), 2026
  with TP 1.01; same rules on XLY/XLP/XLU/XLB/XLC: only 18 of 131 signals priceable (thin options). #8 overnight
  REJECTED: 10 sector ETFs median PF 1.09 at doubled cost (4/10 clear 1.1), 2020-22 index ETFs 1.03-1.10.
- IBS: SPY skipped 4/5 days for the breakout, but the 2-open cap was full on 3 of them; cost at most 1 entry.
- Clock: every weekday job ran Dec 7-11; no missed day. Timer audit items closed. 85 tests pass.
- Data: XLK/XLV/XLI daily and SPY 1h appended through Dec 11, SPY 15m replaced (60 days); new data/c2 XLY, XLP, XLU,
  XLB, XLC daily 2016-2026; data/options/weekly_1212_put_bars.csv (17,769 bars).
- BACKLOG: #8 rejected, #16 confirmed, #15 on watch, new #25 thin-strike guard (priority 1), #23 to priority 3.
- Proposals to C (nothing changed): keep C2 (with a retire test) and CW; test/adopt a thin-strike guard (#25); drop
  the D overnight idea.
- Next: Mon Dec 14 IBS 5-day exits; Tue Dec 15 B exits (B's 3rd and 4th closed trades); watch the first live use of
  the exit retries and the leg-clash fallback; Dec 24/31 holiday strike gaps. Evening research: #25 on saved bars
  (needs no C OK to test), or #18 if C OKs it.

## 2026-12-11 (evening research, 4:45 PT)
- Market: S&P 500 +0.28% to 7,066.17 (week -3.2%, 9.6% off its Oct 6 record, ~29 pts above the 10% correction
  line), Nasdaq +1.09%, Dow -0.31%, Russell -0.26%; VIX 23.25 (from 26.23), 10-yr ~4.88%, WTI -6% to ~$77.
  Why: chip rebound (SOX +4.2%, Broadcom +8.7% on its AI chip outlook, MU +6.6%); oil slide sank energy and the Dow;
  META +5.9% (JPMorgan top 2027 pick). SPY 705.29 still 4.1% under its 200-day, QQQ 6.6%, IWM 6.0%: no trend change.
  Mon Dec 14: no US data, Oracle after the close. Tue PPI, Wed retail sales, Thu BoE/ECB + Micron/Nike, Fri BoJ +
  quad witching (third Friday, Dec 18).
- E: holds QQQ Jan 22 2027 669/663 put debit, closing mid 3.35 vs 3.51 paid (-5%), thesis intact (under all three
  averages, 677 invalidation 5.7% away): keep, close_ids empty. No closed E trade. Plan for Mon Dec 14: NO new idea
  (plans/E.json empty). META is the only chart where news, trend and level agree, but the executor can't buy it
  ($974 natural for a $5 spread) and it is stretched (RSI(2) 92); the bear names that fit sit on support after
  rebound candles (NVDA, GOOGL new lows then closes at 72% / 89% of the range). Fit check of the universe (Jan 29
  calls, closing quotes): only NVDA, GOOGL, SPY, QQQ, IWM can be bought; AAPL, MSFT, AMZN, TSLA, META cost more than
  their width at natural (that is why MSFT never placed). E_LESSONS note; BACKLOG #22 updated for C.
- Fixed (AUDIT_LOG): E's picker could accept a debit spread costing its width or more at natural (can't make money);
  now requires natural < width. New test fails on the old code; 85 pass, GitHub Tests green.
  Caught before push: a probe of mine overwrote plans/E.json with a test NVDA plan; replaced with the real plan.
- D: virtual $4,665.72. Dip 2 closed (-$188), IWM Dec 24 257/252 open (mid 0.96 vs 0.95 credit, ~flat); breakout
  5 trades, 1 win, -$146.28, PF 0.44; IBS 0 closed, QQQ 3 (~-$6) and IWM 9 (~-$71) at Friday's close, max-hold exit
  Mon Dec 14. Nothing working yet, nothing broken (SPY clash fixed by the auditor); every part under 15 trades, so
  no bench and no rule proposal.
- Tested BACKLOG #10, 0DTE iron condors on calm days: FAIL (results/2026-12-11-condor.md; lab/condor.py + manual
  Actions job research-condor.yml, read-only data; 707 days of SPY/QQQ 1-min stock and option bars). 48 versions.
  Picked on older (12:00, 0.5% away, $5 wings, opening range < 0.5%): unseen SPY doubled PF 1.17 (+$2.20 a trade,
  220 trades), QQQ 1.63, but nearby 1 of 7 profitable. Before costs all 48 versions profit on unseen (median PF ~1.5)
  but $4-8 of costs per condor eat it ($2 wings 0 of 24 at doubled). No calm filter helped consistently. Also added
  Dec 7-11 VIX bars (Yahoo via Apify) and the Dec 9 FOMC / Dec 10 CPI dates to data/.
- Next session: Monday is IBS max-hold exit day (QQQ, IWM) and B's SPY/QQQ spreads exit Tue Dec 15; watch E's QQQ
  vs its 20-day (651) after Oracle. Next backlog idea: #18 if C OKs it, else #9 (low hopes) or #12. The
  research-scalper and research-condor jobs can be deleted after the weekly review.

## 2026-12-11 (auditor, 1:47 PT)
- Closes (Yahoo = Alpaca): SPY 705.29, QQQ 640.57, IWM 263.25, DIA 490.21, XLK 156.07, XLV 179.46, XLI 163.53.
  Signals at the close = the trader's calls. No classic trade anywhere (IWM/DIA under their 200-day), so C, C2, CW
  correctly did nothing. Ledger = Alpaca fills; no ledger changes.
- D dip had 3 signals (SPY, IWM, DIA): IWM opened Dec 24 257/252 at 0.95 ($405). D breakout long 23 SPY -$79.73
  (D $4,665.72). IBS held QQQ/IWM (day 4 of 5, exit Mon). B holds both spreads (exit Tue). E holds QQQ (-5%).
- Medium, FIXED: D's SPY order was rejected because it had to buy the 685 put that B is short; one Alpaca account
  nets contracts, so it read the buy as a close. The picker now skips an expiration whose legs would cross another
  strategy's position and tries the next one (like the Dec 7 missing-strike fix). 2 new tests, 78 pass.
- Low: D DIA had no $5-lower strike in Christmas Eve's thin Dec 24 list (rule skip; same next week). E's MSFT plan
  never placed: the executor needs the natural cost under the cap, and MSFT's $5-strike quotes made even the
  narrowest spread cost $586 at natural.
- Next: evening research: check natural cost before planning a $5-strike E name. Weekly review: holiday-week strike
  gaps (try a strike $1-2 away?), and count clash fallbacks in the trader reports.

## 2026-12-10 (evening research, 4:43 PT)
- Market: S&P 500 -2.91% to 7,046.57 (9.9% off its Oct 6 record), Nasdaq -3.03%, Dow -3.13% (-1,587), Russell
  -2.99%, VIX ~26.2 (+27%), 10-yr flat 4.93%, ~95% of S&P stocks down, tech -4.2%. Why: Nov CPI in line (headline
  -0.1% m/m, 3.7% y/y; core +0.2%, 2.9%) but "sticky" the day after the Fed's hike + 2 more dotted; AI-funding scare
  (Nscale ramp-down at its West Virginia campus, Anthropic's ~$45B commitment in question; CoreWeave, Nebius, CAT
  down); NVDA -5.5% (10-Q: SEC/DOJ probes). Everything closed at its low: SPY 703.50 (4.3% under its 200-day 735.26,
  close at 3% of range), QQQ 632.60 (7.8% under), IWM 264.13 (5.7% under). Fri Dec 11: no US data listed; PPI Tue
  Dec 15, retail sales Wed Dec 16, monthly options expiration Fri Dec 18.
- E: QQQ Jan 22 2027 669/663 put debit mid ~4.19 vs 3.51 paid (+19%): thesis intact (QQQ 632.60, 677 invalidation
  7% away), keep; nothing in close_ids. Plan for Fri Dec 11: MSFT put debit, $400, wrong above 458 (closed under its
  200-day 448.44 and Dec 4 low 446.13; 20-day falling 6%/10d; Outlook-outage and EU gatekeeper news + AI/Fed).
  No other idea: SPY/IWM mid-range, NVDA/GOOGL/TSLA on multi-month lows, AAPL/AMZN on support, META mixed.
  Both E bets would be the same tech-down story; a 1-3 day bounce is likely after closes at the lows. E_LESSONS note.
- D: virtual $4,745.45 (closed). Dip 2 trades -$188 (both lost holding through FOMC + CPI); breakout 4 trades,
  1 win, -$66.55, PF 0.63 (today's short +$113.86, the first win); IBS 0 closed, 2 open (3 QQQ @642.73 ~-$30,
  9 IWM @271.10 ~-$63 at the close), max-hold exit Mon Dec 14 unless IBS > 0.8 first. Every part under 15 trades:
  too early to judge; nothing broken; no rule-change proposal.
- Tested BACKLOG #24 EMA/VWAP QQQ 1-min option scalper (C's reel): FAIL (results/2026-12-10-scalper.md). New
  lab/scalper.py + manual Actions job .github/workflows/research-scalper.yml (read-only Alpaca data; raw minute
  bars stay in the Actions cache, only results committed): 287,921 QQQ 1-min bars 2024-26, real 1-min option prices,
  7,941 signals (11/day). The signal predicts nothing: QQQ 5-60 min later, no costs, PF 0.92-1.04, avg ~0 bp.
  24 option versions, 0 profitable at real or doubled cost; picked on older (0DTE, stop 25%, lock +50%, trail 25%)
  unseen doubled PF 0.77 (1,463 trades at 1 contract, 31% wins, -$11,291), no-cost 0.98; nearby 0 of 5; best unseen
  PF even at zero cost 1.11. ~250 numbers looked at. Spot-checked one trade against Alpaca bars: matches.
- Fixed: lab/structure.py crashed on data/*_daily.csv (no symbol column since the Alpaca refresh); test added,
  AUDIT_LOG. 76 tests pass.
- Next session: check E's MSFT fill (cap $400, strikes/width) and the QQQ trade vs its +50% exit (5.27); D's IBS
  exits Mon Dec 14. Next backlog idea: #18 if C OKs it, else #10 (0DTE iron condors on calm days) or #9 (expect
  little from VWAP filters after tonight). The research-scalper job can be deleted once the weekly review is done.

## 2026-12-10 (auditor, 1:47 PT)
- CPI day, S&P -2.9%. Closes (Yahoo): SPY 703.50, QQQ 632.60, IWM 264.13, DIA 491.58, XLK 154.20, XLV 179.64,
  XLI 162.46. Signals at the close = the trader's calls (no flips). Ledger = Alpaca fills; no ledger changes.
- B opened SPY Dec 23 685/680 (0.92, $408) and QQQ Dec 24 613/608 (1.12, $388). D closed its dip spreads on exit
  day: SPY -$137, QQQ -$51 (both filled in 1 step, so the new exit retries are still untested live: keep the
  12:38 backup on). D breakout short 19 SPY +$113.86 (first win). IBS held QQQ/IWM (day 3 of 5). E holds (+19%).
- Low: C2's first-ever signal (XLV) got no trade. The 0.30-delta strike (176/171) had open interest 8/11 and no bid
  on the 171, so natural was 0.38 credit = $462 risk, over the $450 cap. Rules followed; liquidity is the issue.
- Research: #8 overnight hold re-checked: method sound, data/ opens = Yahoo; extra tickers XLK PF 1.28, XLI 1.44,
  XLV 0.88 (2 years, doubled cost). Holds on the 4 index ETFs, not universal.
- Next: weekly review counts C2 signals vs fills per ticker (XLV/XLI thin strikes) and re-checks #8.

## 2026-12-10 (chat, 11:50 PT)
- C shared a reel (@nickafischer): Python bot on Alpaca trading QQQ options off 1-min candles, 9/21/50 EMA + VWAP
  crossover entries, exits first (stop, trailing stop, profit lock, daily loss limit), paper for months first.
  Claude's read: process is sound and matches the lab; the entry is a common signal that whipsaws in chop; the
  reel's +$5,132 / 92% win rate has no dates, size, trade count or drawdown, so it is not evidence.
- C wants it tested: added BACKLOG #24, then (11:57 PT) C bumped it to priority 1. No rules, jobs or code changed.
- Next: tonight's evening research tests #24 first (ahead of #18/#9). Backtest first; a paper bot only if it passes
  and C approves.

## 2026-12-09 (evening research, 4:43 PT)
- Market: S&P 500 7,258.07 (+0.01%), Nasdaq 24,063.38 (+0.16%), Dow -0.01%, Russell 2000 +0.68%, VIX 20.57 (-5.8%),
  10-yr ~4.94-4.96% (down ~5-7 bp). Fed hiked 25 bp to 4.00-4.25% with dots for 2 more hikes in 2027 (median 4.6%):
  S&P/Nasdaq fell ~1.4-1.5% after 2 PM ET, then recovered during Chair Warsh's presser. MU +11.1% (buyback), NVDA
  +2.3% (132.82), MSFT -4.0% (457.89), TSLA -4.3% (349.02, RSI(2) 1.3). After the close: AVGO beat and guided Q1
  $38.7B vs $36.98B (+2.85% after hours); ADBE's FY27 outlook below consensus; NVDA filed its late 10-Q (material
  weaknesses). Thu: CPI 8:30 ET (~3.7% y/y expected; core 0.2-0.3% m/m by source), jobless claims, 30-yr auction.
  SPY 1.1% under its 200-day (733.05), QQQ 4.6% under (685.01), IWM 2.5% under (279.30): still under, trend stalled.
- E: open QQQ Jan 22 2027 669/663 put debit (paid 3.51, mid ~2.92 at 4:14 PM ET, -$59): thesis intact (QQQ 653.69
  under its 20/50/200-day, lower highs, 677 invalidation 3.6% away). Keep, nothing in close_ids. No new idea for Thu
  Dec 10 (plans/E.json empty): CPI lands before E's entry but after this plan; the bear charts sit on support (MSFT
  446, TSLA 338-349, NVDA 124.30 low) and AAPL's bull chart has no news. Process note in notes/E_LESSONS.md.
- D: virtual $4,819.59. Breakout 3 trades, 0 wins, -$180.41 (all shorts; today's entered 2:30 PM ET, 30 min after the
  Fed statement, flattened -$76.18). Dip spreads SPY 705/700 (mid ~0.86 vs 0.86 credit, ~$0) and QQQ 625/620 (~0.74
  vs 1.20, ~+$46, wide quotes) exit Thu. IBS QQQ 3 (+$34) and IWM 9 (+$10) open, day 2 of 5. No part near 15 trades;
  nothing broken. New proposal for D: overnight part (BACKLOG #23, from #8 below), waits on weekly review + C.
- Tested BACKLOG #8 overnight hold (lab/overnight.py, results/2026-12-09-overnight.md): PASS on shares, thin edge.
  6 versions; "after a down day" chosen on 2007-16 (tie with IBS < 0.5); unseen 2017-26 at doubled cost PF SPY 1.17,
  QQQ 1.17, IWM 1.16, DIA 1.11; every nearby version profitable; 34/40 ticker-years profitable (2022 flat/down).
  Deciding at 3:30 PM ET agrees 92-93% with the same result. Thin: break-even near 0.05% per round trip, ~$1 a night
  on $2,500. ~160 numbers looked at. Candidate only until the auditor and Saturday review re-check. 2 tests, 67 pass.
- Next session: after CPI, check D's SPY/QQQ dip exits (first live use of the new exit retries) and E's QQQ trade vs
  its 20-day (656.64). Next backlog idea: #18 if C OKs it, else #9 (opening-range breakout + VWAP, for #17).

## 2026-12-09 (auditor, 1:47 PT)
- Closes (Yahoo): SPY 724.75, QQQ 653.69, IWM 272.44, DIA 507.60, XLK 160.87, XLV 183.81, XLI 168.58. Fed day: stocks
  fell after 2 PM ET, then rallied in the last 30 minutes. No classic signal anywhere, so C, C2, CW correctly did nothing.
- B closed both spreads on its exit day: QQQ -$75 (script), SPY -$60 (the 12:38 Claude backup; the script had given
  up). B flat, $4,865. D breakout short 21 SPY -$76.18 (D $4,819.59). Ledger = Alpaca; no ledger changes.
- Medium, fixed: the script trader canceled a rule exit after 4 minutes with 32 minutes left. Closing orders now get
  up to 4 more re-quoted tries at natural (entries unchanged). 2 new tests, 65 pass.
- Low, open: IBS at the close was QQQ 0.88 / IWM 0.82 (sell level 0.8) vs 0.07 / 0.13 at the run, so the research's
  close rule would have sold both today. Alpaca's option position marks are stale (E shows $0.04 for a ~$2.92 spread).
- Next: watch the first live exit that needs the extra tries (D's SPY/QQQ dip spreads exit Thu, CPI day); keep the
  12:38 backup on until then.

## 2026-12-09 (close check backup, 12:38 PT)
- Script trader closed B's QQQ 634/629 (1.76 debit, -$75) but B's SPY 711/706 close went unfilled up to 1.70 and was
  canceled at 12:27 PT. Backup closed it at mid 1.50 debit at 12:42 PT (id lps-SPY-20261209-close-r3), -$60.
  B Loose is now flat, virtual $4,865. No entries: classic RSI(2) SPY 15.7, QQQ 26.0, IWM 4.0, all under the 200-day;
  loose SPY 15.7 < 25 but no same-day re-entry on an exit day. C Big flat, $5,000. No A or orb orders found.
- Next: auditor should look at why the script's close step gave up while the spread filled at mid 15 min later
  (a 1-minute wait at natural may be too short on a Fed day).

## 2026-12-08 (evening research, 4:43 PT)
- Market: S&P 500 +0.48% to 7,257.08, Nasdaq +0.84%, Dow +0.63%, Russell -0.32%, VIX ~21.8 (-6%). Software rebound
  (MSFT +4.0%, Okta/SailPoint ~+10%); chips weak (NVDA -0.8% to 129.86, 5th down day: NT 10-Q, DOJ GPU-diversion case,
  Huang at House Intel Thu). 10-yr ~5.00%. Wed: Fed decision 2 PM ET (25 bp hike to 4.00-4.25% ~93-95% priced, new
  dots, presser 2:30), Broadcom + Adobe after the close; Thu: CPI + claims 8:30 ET, Costco after the close.
  SPY 1.2% under its 200-day (hammer today), QQQ 5.1% under, IWM 3.1% under: still a downtrend under the 200-day.
- E: open QQQ Jan 22 669/663 put debit (paid 3.51, mid 3.07 at the close, -$44): thesis intact (under falling
  20/50/200-day, 677 invalidation 4.2% away), keep. No new idea for Wed (plans/E.json empty): Fed decision lands
  after E's entry time and nothing lined up on news + trend + levels (notes/E_LESSONS.md). Nothing to close.
- D: virtual $4,895.77. Breakout 2 trades, 0 wins, -$104.23 (stopped out today, -$99.53). Dip spreads SPY 705/700 and
  QQQ 625/620 open (exit Thu), IBS 3 QQQ (+~$16) and 9 IWM (-~$8) open, day 2 of 5. No part near 15 trades, nothing
  broken (today's fixes were the auditor's). No rule-change proposal.
- Tested BACKLOG #19 (earnings filter for C's rules on 7 mega caps): FAIL (results/2026-12-08-earnings-filter.md).
  Earnings dates from SEC EDGAR 8-K Item 2.02 (data/events/earnings.csv, lab/earnings.py). 0 of 8 versions pass:
  main kept PF 0.98 at doubled costs (no filter 1.00), best window 1.08, exit-before-earnings 0.94. On older shares
  (2016-23) earnings-window trades did better. ~60 numbers looked at. New: lab/earnings.py, lab/earnings_filter.py,
  3 tests (63 pass).
- Next session: if C OKs #18 (patient orders) test it on a clone; otherwise #8 overnight hold (shares, cheap) or #9
  (opening-range breakout + VWAP, for D's everyday goal #17). Watch the Fed (Wed 2 PM ET) and CPI (Thu): B's spreads
  exit Wed, D's dip spreads exit Thu; E's QQQ thesis gets its first real test.

## 2026-12-08 (auditor, 1:47 PT)
- Closes (Yahoo): SPY 724.36, QQQ 649.73, IWM 270.49, DIA 507.52, XLK 159.55, XLV 185.10, XLI 166.77. No classic
  signal (IWM RSI(2) 5.76 but under its 200-day), so C, C2, CW correctly did nothing. B holds to Wed, D dips to Thu.
- Trades today: E opened QQQ Jan 22 2027 669/663 put debit at 3.51 ($351, cap $400). D breakout short 27 SPY stopped
  out: -$99.53 (D virtual $4,895.77). IBS: no buys or sells. Everything matches Alpaca; every job ran from the clock.
- Medium, fixed: the 2:05 PM data refresh never worked (Yahoo blocks GitHub with HTTP 429, job still showed green);
  data/ stuck at Dec 4. Daily SPY/QQQ/IWM/DIA now fall back to Alpaca; VIX and intraday files still open.
- Low, fixed: trader's virtual-account table showed D at $5,000 (spreads only, now labeled); E ledger row missing
  the year. Low, open: GitHub's late overnight timer runs (harmless until phone alerts are set up). 60 tests pass.
  Verified: tonight's 22:05 UTC refresh filled data/ through Dec 8 from Alpaca (closes = Yahoo).
- Next: VIX and SPY 1h/15m files still stale (need another source); B's SPY/QQQ exits Wed (FOMC day).

## 2026-12-07 (evening research, 4:43 PT)
- Market: S&P 500 -1.02% to 7,222.54, Nasdaq -1.49%, Dow -0.67%, Russell -1.7/-1.8%, VIX +7.5% to 23.29. Chips/AI
  sold off again (NVDA -5.7% to 130.87 after delaying its 10-Q over "material weaknesses"; MU -8%), TSLA -10.4% (ended
  SpaceX merger talks), 10-yr 5.00%. Fed decision Wed 2 PM ET: 25 bp hike to 4.00-4.25% fully priced; CPI Thu
  (consensus 0.0% m/m, core 0.2%); Broadcom + Adobe earnings this week. SPY 1.6% under its 200-day, QQQ 5.9% under.
- E plan for Tue Dec 8: QQQ put debit, $400 cap, wrong above 677 (lower highs 726/701/696/676/675, under falling
  20/50/200-day, gap-downs Dec 4 and 7). Same thesis as Friday's plan, which was skipped today: halfway price $301 vs
  its $300 cap. Process note in E_LESSONS; E spread-shape proposal added (BACKLOG #22). No open E trades, nothing to close.
- D: virtual $4,995.30. Breakout 1 trade -$4.70; dip spreads SPY 705/700 and QQQ 625/620 open (IWM skipped by the
  strike bug the auditor fixed, DIA unfilled on thin quotes); IBS holds 3 QQQ and 9 IWM. Too early to judge any part
  (needs 15+ trades each); nothing broken after today's two auditor fixes. Both dip spreads hold through FOMC and CPI.
- Tested BACKLOG #11 big-event days (lab/event_days.py, results/2026-12-07-event-days.md): FAIL. Official FOMC/CPI/
  jobs dates 2006-2026 (data/events/us_events.csv). 0 of 72 skip versions pass; the 6 candidates from 2007-18 all
  failed on 2019-26. C and CW's event-day entries were their best option trades (C: PF 15.49 on 23 vs 1.40): no skip.
  Weak lead only for B/D dips opened the day before an event (BACKLOG #21, priority 2). ~178 comparisons counted.
  2 new tests, 59 pass.
- Next session: re-check E if the QQQ trade opens (fill vs cap, entry price); after FOMC (Wed) and CPI (Thu) review
  B/D spreads held through them; next backlog idea: #19 (earnings filter for stocks) or #18 (needs C's OK).

## 2026-12-07 (auditor, 1:47 PT)
- Closes (Yahoo): SPY 721.14, QQQ 644.16, IWM 271.44, DIA 504.42, XLK 157.23, XLV 185.34, XLI 166.91. RSI(2):
  6.34 / 12.40 / 7.82 / 11.27 / 14.02 / 76.50 / 14.26. All under their 200-day except XLV, so no classic signal:
  C, C2, CW correctly did nothing. D dip signals on all 4; B holds SPY/QQQ to Wed. No A orders.
- First day of the clock: every job ran (morning numbers, E x4, trader, D every 15 min) except one D check at
  19:15 UTC (3 clock runs stuck in GitHub's queue).
- Medium, fixed: D's IWM spread was skipped because IWM's new Dec 21 weekly lists only a few strikes (no 262).
  The picker now tries the next-closest expiration in the 10-18 day window. Low, fixed: D Wild crashed at 9:30 ET
  with no bars yet. 2 new tests, 57 pass.
- Low, noted: DIA spread never filled (thin quotes); IBS decides ~35 min early (QQQ 0.19 then, 0.39 at the close;
  2-year check still PF ~1.45, a bit weaker than at the close); E's first trade skipped (cost $301 vs $300 cap).
- Ledger = Alpaca, no change. Next: weekly review watches DIA fills (C2) and wibs vs the lower expectation.

## 2026-12-07 (chat, Mon ~11:25 PT): skip bad days (BACKLOG #11 raised)
- C (reel @teaguehib, posted today): check the economic calendar and skip low-probability days. This week (official
  calendars): FOMC Dec 8-9, decision Wed 11:00 AM PT, press conference 11:30 AM PT; CPI Thu Dec 10 5:30 AM PT.
- For the bots: BACKLOG #11 raised to priority 1 with a clear test (do trades opened/held around FOMC, CPI, jobs
  days and holiday weeks do worse?). Next for the evening research. No rule changes.
- For C's manual trading: tried to add a RED/YELLOW/GREEN "trade day" rating (rules of thumb) to the morning brief
  task (trig_01KEEHN4n1bnjjgtkRfTyggD); the update was blocked by a permission check in this session. Waiting on C.

## 2026-12-07 (chat, Mon ~10:45 PT): flow-following idea (BACKLOG #20)
- C asked about the account: equity $99,875.62, open P/L about -$102 (B's SPY 711/706 -$64, QQQ 634/629 -$76,
  D breakout short 27 SPY +$38; short sold 8:30 AM PT at 720.43, C confirmed it is D's bot).
- C wants to test "follow big option buys" from an Instagram reel (@4c_ema, Unusual Whales filters) on Unusual
  Whales itself. Blocker: UW data needs a paid API key (7-day free trial, then $99+/mo); shell and Alpaca can't
  stand in (no ask side, no past open interest). Added BACKLOG #20. Waiting on C to start the trial and add
  UW_API_KEY as a repo secret. Nothing changed in rules or jobs.

## 2026-12-06 (chat, Sun): research-night winners built (C approved all three)
- CW "Big Wide" (lab/config.py): C's classic signal, SPY/QQQ/IWM, $10-wide put spreads (same short put as C),
  $10,000 virtual, $950 cap, 3 open, tag cwps, from Dec 7.
- C2 take profit 50% (`take_profit=0.5`): trader.do_exits closes a C2 spread when its quote mid is half the credit
  or less. C and CW unchanged.
- D IBS shares part (tag wibs, WILD ibs_* settings): trader.do_ibs near the close; buy ~$2,500 when IBS < 0.2, sell at
  IBS > 0.8 or 5 trading days, 2 open. Added to D's scoreboard/stops (wild_learn PARTS "ibs").
- Found while building: Alpaca rejects an order while an opposite-side order on the same stock is open (wash-trade
  rule), and the breakout trades SPY shares too. Guard both ways: IBS waits on SPY while the breakout is active;
  the breakout skips shorts while IBS holds SPY.
- Tests 44 -> 54 (CW contracts and cap, C2 take profit and no-TP for C/CW, IBS buy/sell/5-day/dry run/start date/
  max open/bench, SPY overlap guards, pre-market filter) -> 55. IBS range = regular hours only, all-exchange (SIP)
  5-min bars up to 16 min ago + IEX for the rest (IEX alone sees a narrower range). GitHub dry run 47634107506
  (Sun, outside hours): CW in the table, all checks passed, IBS quiet until its Dec 7 start.
  Watch Monday: first CW, wibs and C2-TP actions in runs/<date>-trader.md; "all-exchange bars not available" notes.

## 2026-12-05 (chat, Sat ~10:15 PT): research night, everything tested
- results/2026-12-05-research-night.md. Pass: C $10 wide (cautious PF 2.85/2.53/1.94; raw 7.97 was inflated by 6
  unpriced trades incl. C's 2 worst losers, filled in at 2.05x). Weak: B $10 wide (1.17 doubled), TP 50% for C2.
  Fail: stops, VIX>20 filter, VIX spike buy, turn of month and IBS as put spreads. Shares: IBS strong, turn of month ok.
- New: lab/night_tests.py, lab/night_options.py, data/old/vix_daily_2006_2016.csv, data/options/night_put_bars.csv.
  44 tests pass. Backlog statuses updated. Proposals to C: C-wide clone, TP 50% for C2, IBS shares for D.

## 2026-12-05 (chat, Sat ~9:45 PT): more ideas queued
- C asked for more strategies to test. Raised to priority 1 with clear rules: #7 turn of the month, #6 fear gauge
  (VIX spike buy; C's put spreads only when VIX > 20), #5 IBS closing-price dip. Order for the evening research:
  #16 wider spreads, #2 C exits, #7, #6, #5, then #17 (everyday strategy for D).

## 2026-12-05 (chat, Sat ~9:40 PT): C2 live on paper from Monday
- C: start C2 Monday so Saturday's review has live trades to check. Added C2 "Big 2" to lab/config.py (C's classic
  rules on DIA, XLK, XLV, XLI; $5,000 virtual; tag c2ps; signals from Dec 7). Trader, checks and ledger handle it
  like C. Morning numbers list the new tickers (wild-dip line only for D's tickers). 44 tests pass.
- Weekly review: re-check C2 (scoreboard + robustness). Auditor: audit c2ps trades.

## 2026-12-05 (chat, Sat ~9:10 PT): C2 backtest (BACKLOG #15)
- C's exact rules on 13 new symbols, real option prices Feb 2024-Nov 2026 (results/2026-12-05-c2-more-symbols.md).
  336 signals, 254 priced. All 13: PF 1.30 real / 1.07 doubled (fail). Stocks 1.19 / 1.00 (fail). ETFs 1.61 / 1.28.
  DIA+XLK+XLV+XLI: 77 trades, +$15.8 avg, PF 1.88 / 1.50, 2026 1.15, worst DD -$300: weak pass, candidate C2.
- Older-period share check 2016-21: signal held on 12 of 13 (XLE 0.78 failed). Stocks' shares fine, their put
  spreads not: earnings gaps and wider spreads likely. New BACKLOG #19 (earnings filter).
- New data: data/c2/ (12 tickers daily 2016-2026), data/options/c2_put_bars.csv. 43 tests pass.
- Waiting on C: C2 on paper now, or after Saturday's review re-check.

## 2026-12-05 (chat, Sat ~9:00 PT): C clones
- C asked to keep C Big unchanged and test changes as copies. Backlog re-ordered: #15 C on more symbols (DIA, sector
  ETFs, mega caps) is first for Monday's evening research, then #16 wider spreads (C and B), #2 exits, #18 patient
  orders, #17 everyday strategy for D. #4 merged into #15.

## 2026-12-05 (chat, Sat ~8:55 PT): C's decisions on A, B, D
- A Small retired (C): config flag `retired`, trader skips its entries, checks skip its missed-signal alarm; new test
  (43 pass). Claude close-check and auditor task prompts updated (no A trades; auditor also checks the clock's runs).
- B stays on probation; C is fine with bigger trades if it finds a winner. Bigger B = wider spreads, tested first
  (BACKLOG #16, priority 1). D runs Monday as an experiment; BACKLOG #17 (priority 1): make D an everyday strategy the
  right way. Next evening research (Mon 4:43 PM) takes #16.

## 2026-12-05 (chat, Sat ~8:45 PT): outside clock live
- GitHub's timer barely fires, so added an outside clock: cron-job.org (C's account) calls clock.yml every 5 min,
  5:00 AM-3:55 PM PT weekdays; lab/clock.py starts whichever of trade, wild, research-e, morning, refresh-data is due
  (skips if already started for that slot). Fine-grained token (Actions read/write, trading-lab only, expires
  2027-12-04) lives only in the cron-job.org job. 7 new tests, 42 pass.
- Verified end to end: cron-job.org test run -> GitHub clock run (ximia) -> "nothing due" (Saturday). First real tick
  Mon Dec 7, 5:00 AM PT. Monday: confirm each job ran from the clock; then C decides on pausing the Claude close check.

## 2026-12-05 (chat, Sat ~7:45 PT)
- GitHub timer fix (a): C signed in to GitHub in the Claude app's browser; Claude re-saved the cron lines in 5 scheduled
  workflows (trade, wild, research-e, morning, refresh-data) as ximia: `1,2,3,4,5` -> `1-5`, same times. 5 commits.
- Alpaca (read-only) at 7:37 PM: B's 2 spreads open, -$51 on Alpaca's last-trade view; no open orders. Market reopens Mon.
- Next: Monday, check that the 5:20 AM morning numbers, ~7:10 AM E executor, D every 15 min and the 12:20/12:38 PM
  trader fire on schedule. If yes, delete timer-test.yml. C still to decide: retire A, B on probation, D pause or run.
- Live test right after: re-saved timer-test.yml as ximia too; 0 scheduled runs from 7:51 to 8:16 PM PT (5 slots).
  The earlier 3 scheduled runs already show ximia as actor, so the cron author likely isn't the problem. Next: fix (b).

## 2026-12-05 (weekly review, Sat 10:13 PT)
- Scoreboard since Dec 4 (results/2026-12-05-weekly-review.md): 0 closed trades in any strategy (need 30 to judge).
  B holds 2 spreads (SPY 711/706, QQQ 634/629, risk $809), -$11.73 at the closing mid incl. $0.23 fees; A, C flat.
  Lab value $11,988.27 of $12,000. Ledger = Alpaca; fees reconciled ($0.45 total).
- Fill cost: B's entries filled $27 and $28 below the trader's first-try mid (~$0.14/leg one way; B's round-trip
  break-even is ~$0.07/leg). Real trades nearby suggest ~$10/$3, so the trader's mid may run high. Tracking weekly.
- Robustness (lab/weekly_robust.py, results/2026-12-05-robustness.csv, 86 cells reported): C confirmed (doubled costs
  PF 1.93; classic signal on never-used 2007-2016 PF 1.58-1.72 on SPY, QQQ, IWM). B rejected (doubled costs 1.09;
  same rules on IWM 0.97, DIA 0.73). A rejected (doubled costs 0.84). First-hour breakout rejected (QQQ unseen 1.06;
  SPY unseen at doubled cost 1.06). D dip SPY+QQQ only (#13): 1.07 at doubled costs, not enough.
- Data: refreshed daily/hourly files (Dec 4 bars had been saved mid-day, now final: SPY 728.08), spy_15m = last 60 days.
  New: data/old/{spy,qqq,iwm}_daily_2006_2016.csv and data/qqq_1h.csv (for robustness checks). 35 tests pass.
- Timers: the 5-minute test fired on schedule twice today (2 of ~210 slots). Schedules can run, but rarely; Monday
  shows whether trader, D, E and morning numbers fire. Keep the Claude close check on.
- Proposals to C (nothing changed): retire A; put B on probation (retire if its first 10 closed trades cost more than
  ~$14/spread vs mid or PF < 1); pause D or run it knowing both parts failed the checks. Backlog re-ordered (#14 first).
- Next week: fill cost on every new trade; B's exit Wed Dec 9 (Fed day); did Monday's scheduled runs fire.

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
