"""BACKLOG #34, a cheaper crash guard for D's live IBS share part (evening research, Dec 31 2026).

Why: #31 (Dec 28) found that skipping IBS dips when the index is more than 10% under its 200-day ("depth 10%") cuts
the 2000-02 drawdown a lot, but it also skipped deep dips that made money (2017-26 profit -39% in the under-200 book).
#34 asks for cheaper insurance for D's LIVE IBS part, which trades in both regimes (above and under the 200-day):
    (a) pause a ticker N trading days after K losing IBS trades in a row on it, or
    (b) trade half size ($1,250) while the index is more than X% under its 200-day.
It only matters if C wants a guard on D's IBS part; #31's depth 10% is the candidate it must beat.

Base rule (D's live IBS rule, unchanged in every version): IBS = (close - low) / (high - low); buy at the close when
IBS < 0.2; sell at the close of the first day with IBS > 0.8, or after 5 trading days; SPY, QQQ, IWM, DIA; one trade
per ticker; $2,500 a trade; at most 2 open; same-day entries in the live ticker order (SPY, QQQ, IWM, DIA); a trade
that exits on a day frees its slot (and its ticker) for that day's entries, as in the #31-#33 books; returns from
adjusted closes (dividends in). Entries start once the ticker's 200-day average exists (same start in every version).
The book is simulated day by day, so a guard that skips a trade can let a later signal take the slot (as live would).
D's daily loss stop and $4,000 floor are left out (no version reaches them at this size in a way that differs).

Versions (all fixed before looking at any result): 14
    live          no guard
    depth10       #31's candidate: skip a new entry when the ticker's close is more than 10% under its 200-day
    streak K/N    after K losing trades in a row on a ticker (trades the book took, P/L after cost <= 0), skip that
                  ticker's new entries for the next N of its trading days after the exit; the count then restarts
                  K in 2, 3, 4  x  N in 10, 20, 40                                                     (9 versions)
    half X        $1,250 instead of $2,500 when the ticker's close is more than X% under its 200-day (still one
                  slot)   X in 5, 10, 15                                                               (3 versions)

Discipline (CLAUDE.md):
    data   = lab.crash_guard.load_all(): data/old 1993-2005 + 2006-2016 + data/ (SPY from 1993, DIA 1998, QQQ 1999,
             IWM 2000), chained by daily returns; cut at END = 2026-12-31 so later refreshes change nothing
    build  = entries 1993-2016: pick here only
    unseen = entries 2017-2026
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress (reported)
    book   = the $ P/L of the trades taken: trades, total $, profit factor ($), avg $ a trade, worst realized $
             drawdown (summed P/L by exit day, as in #31-#33), score = total $ / |worst realized $ drawdown|;
             the worst daily mark-to-market $ drawdown is reported as context
    pick   = among the 12 new versions (streak, half), on build at doubled cost: highest score (tie: higher total $)
    pass   = all of:
             1. build: the pick's score beats both live's and depth10's
             2. unseen: book PF > 1.1, total $ >= 85% of live's (cheap insurance), total $ > depth10's, and worst
                realized $ drawdown no deeper than live's
             3. the insurance pays in BOTH old crashes: worst realized $ drawdown shallower than live's in
                2000-2002 and in Jul 2007 - Jun 2009
             4. nearby: more than half of the other settings of the same guard type (8 streak or 2 half) also have a
                build score above live's and an unseen total $ >= 85% of live's
    seen   = not fully fresh: D's IBS book on 1993-2026 was looked at in #32/#33, and #31 already saw "streak 3/20" on
             the under-the-200-day book (kept 2017-26 PF 2.40 vs 2.43, cut the 1993-2016 $ drawdown -$1,536 -> -$873);
             that is why #34 tests every K/N around it, in the full (both regimes) book, and asks for both crashes.
Extra (context, not part of pass/fail): by-year $ for live / depth10 / the pick; trades skipped or halved; stress cost.

    python -m lab.ibs_guard      # prints tables, writes results/2026-12-31-ibs-guard*.csv
"""
