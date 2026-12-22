"""BACKLOG #26: C and CW priced ~30 minutes before the close (the live trader's timing).

C's 81 option-priced trades (results/real_option_trades.csv, strat C, status ok; SPY/QQQ/IWM, Feb 2024 - Nov 2026)
were priced with each contract's DAILY CLOSE. The live trader decides and orders ~3:20-3:40 PM ET, so here the
same contracts on the same entry and exit days are priced with the LAST TRADE AT OR BEFORE 3:30 PM ET (Alpaca
30-minute option bars), and as a nearby check the last trade at or before 3:00 PM ET.

  C   $5 wide: short ~0.30-delta put, long put $5 lower, $450 cap.
  CW  $10 wide: the same short put, long put $10 lower (results/2026-12-19-weekly-cw-priced.csv), $950 cap.

Same method as lab/weekly_dec19.py c2late: signals still use the daily close (they are re-checked at the live
price by the trader, which the auditor shows agrees on almost every day); an exit-day leg with no trade by the
cutoff uses its last earlier trade (flag "stale"); the exit debit is capped at the width (AUDIT_LOG Dec 18).
A trade whose 3:30 credit breaks the cap or is not a credit is counted as skipped. No setting is tuned: 2 timings
x 2 strategies = 4 priced versions, scored at the lab's 4 cost levels (real/doubled/x3/paper per leg).

    python -m lab.c_late                 # re-run from the saved bars (data/options/c_late_put_bars30.csv)
    python -m lab.c_late <scratch_dir>   # first run: <scratch_dir>/bars30/*.json from get_option_bars (30Min)
Writes results/2026-12-21-c-late-summary.csv and results/2026-12-21-c-late-trades.csv.
"""
import glob
import os
import sys
from datetime import date

import pandas as pd

import lab.weekly_dec12 as w12
from lab.optreal import stats
from lab.weekly_dec19 import bars30_from_json, load_bars30

BARS30 = "data/options/c_late_put_bars30.csv"
LEG = dict(w12.LEG, **{"live ($0.16)": 0.16})  # $ per leg, round trip; live = the $32 a round trip seen so far
CUTOFFS = {"3:30 PM": "15:00", "3:00 PM": "14:30"}   # start time of the last 30-min bar that ends by the cutoff
SPLIT = date(2026, 1, 1)                       # 2024-25 vs 2026 (the newest data)
STRATS = {"C": dict(width=5, cap=450), "CW": dict(width=10, cap=950)}


def trades():
    """C's 81 priced trades with the CW deeper put attached (one row per trade)."""
    c = pd.read_csv("results/real_option_trades.csv")
    c = c[(c.strat == "C") & (c.status == "ok")].copy()
    w = pd.read_csv("results/2026-12-19-weekly-cw-priced.csv")
    w = w.rename(columns={"long_sym": "cw_sym", "credit": "cw_credit", "exit_debit": "cw_exit_debit",
                          "priced_by": "cw_priced_by"})
    m = c.merge(w[["ticker", "entry_day", "cw_sym", "cw_credit", "cw_exit_debit", "cw_priced_by"]],
                on=["ticker", "entry_day"], how="left")
    for col in ("entry_day", "exit_day"):
        m[col] = pd.to_datetime(m[col]).dt.date
    return m.sort_values(["entry_day", "ticker"]).reset_index(drop=True)


def late_at(b30, sym, day, cutoff, stale_ok=False):
    """Last trade at or before the cutoff on `day` (close of the last 30-min bar starting by `cutoff`).
    stale_ok: if none that day, the last trade of the latest earlier saved day (exit days only)."""
    m = b30.get(sym, {})
    bars = [b for b in m.get(day, []) if b[0] <= cutoff]
    if bars:
        return bars[-1][1], ""
    if stale_ok:
        for d in sorted((d for d in m if d < day), reverse=True):
            if m[d]:
                return m[d][-1][1], "stale"
    return None, "missing"


def price(t, b30, cutoff):
    """Price every trade at the cutoff for C ($5) and CW ($10). Returns one row per trade and strategy."""
    rows = []
    for r in t.itertuples():
        legs = {"C": r.long_sym, "CW": r.cw_sym}
        close = {"C": (r.credit, r.exit_debit), "CW": (r.cw_credit, r.cw_exit_debit)}
        for st, cfg in STRATS.items():
            row = dict(strat=st, ticker=r.ticker, entry_day=r.entry_day, exit_day=r.exit_day, short_sym=r.short_sym,
                       long_sym=legs[st], credit_close=close[st][0], debit_close=close[st][1])
            s_in, _ = late_at(b30, r.short_sym, r.entry_day, cutoff)
            l_in, _ = late_at(b30, legs[st], r.entry_day, cutoff)
            s_out, f3 = late_at(b30, r.short_sym, r.exit_day, cutoff, stale_ok=True)
            l_out, f4 = late_at(b30, legs[st], r.exit_day, cutoff, stale_ok=True)
            if None in (s_in, l_in, s_out, l_out):
                row["status"] = "no price by the cutoff"
            else:
                credit = round(s_in - l_in, 2)
                debit = round(min(max(s_out - l_out, 0.0), cfg["width"]), 2)
                risk = (cfg["width"] - credit) * 100
                row.update(credit_late=credit, debit_late=debit, risk_late=round(risk),
                           exit_flags=";".join(x for x in (f3, f4) if x))
                row["status"] = "ok" if credit > 0 and risk <= cfg["cap"] else "skipped (cap/credit at the cutoff)"
            rows.append(row)
    return pd.DataFrame(rows)


def pnl(credit, debit, leg):
    return (credit - debit) * 100 - 2 * leg * 100


def score(credit, debit, days, label, extra):
    out = []
    for cname, leg in LEG.items():
        out.append(dict(test=label, cost=cname, **extra, **stats([pnl(c, d, leg) for c, d in zip(credit, debit)], days)))
    return out


def summarize(priced):
    """priced: {timing: DataFrame from price()}. Close-priced rows use the same trades as each late version."""
    rows = []
    for st in STRATS:
        base = priced["3:30 PM"]
        b = base[base.strat == st]
        rows += score(b.credit_close, b.debit_close, b.exit_day, f"{st} at the close (all 81)", dict(strat=st, timing="close"))
        for timing, df in priced.items():
            d = df[(df.strat == st) & (df.status == "ok")]
            rows += score(d.credit_close, d.debit_close, d.exit_day, f"{st} at the close (same {len(d)} trades)",
                          dict(strat=st, timing=f"close (same as {timing})"))
            rows += score(d.credit_late, d.debit_late, d.exit_day, f"{st} at {timing}", dict(strat=st, timing=timing))
            for per, mask in (("2024-25", d.entry_day < SPLIT), ("2026", d.entry_day >= SPLIT)):
                g = d[mask]
                rows += score(g.credit_late, g.debit_late, g.exit_day, f"{st} at {timing}, {per}",
                              dict(strat=st, timing=timing, period=per))
                rows += score(g.credit_close, g.debit_close, g.exit_day, f"{st} at the close (same trades), {per}",
                              dict(strat=st, timing=f"close (same as {timing})", period=per))
            for tk in ("SPY", "QQQ", "IWM"):
                g = d[d.ticker == tk]
                rows += score(g.credit_late, g.debit_late, g.exit_day, f"{st} at {timing}, {tk}",
                              dict(strat=st, timing=timing, ticker=tk))
    return pd.DataFrame(rows)


def all_trades(priced):
    """Every one of the 81 trades: the cutoff price where it exists, else the close-priced (or, for CW's 6 deeper
    puts that never traded, the skew-model) result. Keeps losers that have no 3:30 price in the count."""
    rows = []
    for timing, df in priced.items():
        for st in STRATS:
            d = df[df.strat == st]
            ok = d.status == "ok"
            credit = d.credit_late.where(ok, d.credit_close)
            debit = d.debit_late.where(ok, d.debit_close)
            rows += score(credit, debit, d.exit_day, f"{st} at {timing} (all 81: {int((~ok).sum())} at close/model)",
                          dict(strat=st, timing=f"{timing} + rest at close"))
    return rows


def timing_cost(priced):
    """Average $ per trade the cutoff costs vs the close on the same trades (before trading costs), with a rough
    noise band (2 standard errors) and the median, so a few odd last trades can't pass as a timing effect."""
    out = []
    for timing, df in priced.items():
        for st in STRATS:
            d = df[(df.strat == st) & (df.status == "ok")]
            diff = (d.credit_late - d.credit_close) * 100 + (d.debit_close - d.debit_late) * 100
            entry = ((d.credit_late - d.credit_close) * 100).mean()
            exit_ = ((d.debit_close - d.debit_late) * 100).mean()
            se = diff.std(ddof=1) / len(diff) ** 0.5
            out.append(dict(strat=st, timing=timing, trades=len(d), entry_vs_close=round(entry, 2),
                            exit_vs_close=round(exit_, 2), total_per_trade=round(diff.mean(), 2),
                            two_se=round(2 * se, 2), median=round(diff.median(), 2),
                            better_than_close=int((diff > 0).sum()), worse=int((diff < 0).sum()),
                            skipped=int((df[df.strat == st].status != "ok").sum()),
                            stale_exits=int(d.exit_flags.str.contains("stale").sum())))
    return pd.DataFrame(out)


def save_bars(scratch, t):
    """Keep only the days each contract is needed (entry day through exit day of its trade)."""
    df = bars30_from_json(sorted(glob.glob(os.path.join(scratch, "bars30", "*.json"))))
    keep = set()
    days = sorted(df.day.unique())
    for r in t.itertuples():
        span = [d for d in days if r.entry_day.isoformat() <= d <= r.exit_day.isoformat()]
        for s in (r.short_sym, r.long_sym, r.cw_sym):
            keep.update((s, d) for d in span)
    sel = df[[(s, d) in keep for s, d in zip(df.symbol, df.day)]]
    sel.to_csv(BARS30, index=False)
    return len(df), len(sel)


def main(argv):
    t = trades()
    if len(argv) > 1:
        fetched, kept = save_bars(argv[1], t)
        print(f"30-min bars: {fetched} fetched, {kept} kept in {BARS30}")
    b30 = load_bars30(BARS30)
    priced = {k: price(t, b30, v) for k, v in CUTOFFS.items()}
    summ = pd.concat([summarize(priced), pd.DataFrame(all_trades(priced))], ignore_index=True)
    tc = timing_cost(priced)
    summ.to_csv("results/2026-12-21-c-late-summary.csv", index=False)
    tc.to_csv("results/2026-12-21-c-late-timing-cost.csv", index=False)
    allp = pd.concat([df.assign(timing=k) for k, df in priced.items()])
    allp.to_csv("results/2026-12-21-c-late-trades.csv", index=False)
    pd.set_option("display.width", 200)
    print(tc.to_string(index=False))
    show = summ[(summ.cost.isin(["real", "doubled", "paper"])) & summ.get("ticker", pd.Series(dtype=str)).isna()]
    print(show[["test", "cost", "n", "win_pct", "avg", "total", "pf", "worst_dd"]].to_string(index=False))
    return summ, tc, allp


if __name__ == "__main__":
    main(sys.argv)
