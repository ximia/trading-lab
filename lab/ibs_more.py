"""BACKLOG #33, D's IBS part on more tickers or a bigger cap (evening research, Dec 30 2026).

Why: D's IBS part (live since Dec 7: SPY, QQQ, IWM, DIA; IBS < 0.2 buy at the close, sell at the first close with
IBS > 0.8 or after 5 trading days; ~$2,500 a trade, at most 2 open) is D's every-day lead, but it trades slowly
(4 closed trades in 3 weeks). The auditor's checks (Dec 23, Dec 29) showed the same IBS signal is profitable on the
SPDR sector ETFs. Question: does a bigger list of tickers, or more open slots, make the D BOOK better (more $ per $
of drawdown), or do the extra signals just pile onto the same down days (sector ETFs move together)?

Rule (D's live rule, unchanged in every version): IBS = (close - low) / (high - low) on the entry day; buy at the close
when IBS < 0.2; sell at the close of the first day with IBS > 0.8, or after 5 trading days; one trade per ticker at a
time; returns from adjusted closes (dividends in). Slots are filled first come, first served by entry day; on the same
day in ticker-list order (the live trader's order: index ETFs first, then sectors alphabetically). A slot whose trade
exits on a day is free for that day's entries (as in the earlier $ books, lab/crash_guard.py).

Versions (all fixed before looking at any result): 3 universes x 5 sizings = 15
    universes  idx4   SPY, QQQ, IWM, DIA (live)
               idx7   + XLK, XLV, XLI (C2's ETFs)
               idx13  + XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY (the 9 SPDR sectors with data from 2016;
                      XLC left out: it starts in June 2018)
    sizings    2 x $2,500 (live), 3 x $1,667, 4 x $1,250     (same $5,000 most at work = D's bankroll, no margin)
               3 x $2,500, 4 x $2,500                        (bigger cap: up to $7,500 / $10,000 at work = margin)
Nearby settings of the pick (reported, used for "most nearby"):
    the pick's universe with the other sizings of the same exposure class, the pick's sizing on the other two
    universes, the pick with IBS < 0.15 and < 0.25, and the pick with "lowest IBS first" instead of ticker order.

Discipline (CLAUDE.md):
    data   data/{spy,qqq,iwm,dia}_daily.csv (from Dec 22 2016) and data/c2/*_daily.csv (Yahoo, from 2016); every
           ticker cut at 2026-12-04, the last day all files share
    build  = entries 2017-01-03 .. 2021-12-31: pick here only
    unseen = entries 2022-01-01 .. 2026-12-04
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress
    book   = the summed $ P/L of the trades taken, by exit day: trades, total $, profit factor ($), avg $ a trade,
             worst $ drawdown (realized, as in #31/#32), and score = total $ / |worst $ drawdown|
    pick   = on build at doubled cost, among versions with book PF > 1.1: highest score (tie: higher total $)
    pass   = the pick is not the live version, and on unseen at doubled cost: book PF > 1.1, total $ >= the live
             version's, score > the live version's; and more than half of its nearby settings (above) also have
             PF > 1.0 and a score above the live version's on unseen
    note   = the per-ticker IBS signal on sector ETFs 2017-26 has been SEEN (auditor checks Dec 23 and Dec 29, and
             research night #5 for the index ETFs); what is new here is the book: slots, sizing and overlap.
Extra (context, not part of pass/fail): per-ticker share stats by period; how often a signal found no free slot;
how many days 3+ tickers signal at once; the live version vs the pick by year.

    python -m lab.ibs_more      # prints tables, writes results/2026-12-30-ibs-more*.csv
"""
