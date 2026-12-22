"""BACKLOG #26 study (C and CW priced at 3:30 PM ET): cutoff prices, stale exits, width cap, cap skips (offline)."""
from datetime import date

import pandas as pd

from lab import c_late as cl

E, X = date(2025, 3, 3), date(2025, 3, 6)


def _b30():
    # symbol -> day -> [(bar start, close, volume)]
    return {
        "S": {E: [("14:30", 3.10, 5), ("15:00", 3.00, 5), ("15:30", 2.90, 5)], X: [("15:00", 0.50, 3)]},
        "L5": {E: [("15:00", 2.00, 5)], X: [("15:00", 0.30, 2)]},
        "L10": {E: [("15:00", 1.20, 5)], date(2025, 3, 5): [("13:00", 0.10, 1)]},   # no trade on the exit day
    }


def test_late_at_uses_the_last_bar_by_the_cutoff():
    b = _b30()
    assert cl.late_at(b, "S", E, "15:00") == (3.00, "")
    assert cl.late_at(b, "S", E, "14:30") == (3.10, "")
    assert cl.late_at(b, "L5", E, "14:30") == (None, "missing")          # first trade after 3:00 PM
    assert cl.late_at(b, "L10", X, "15:00") == (None, "missing")
    assert cl.late_at(b, "L10", X, "15:00", stale_ok=True) == (0.10, "stale")


def _t(**kw):
    base = dict(ticker="SPY", entry_day=E, exit_day=X, short_sym="S", long_sym="L5", cw_sym="L10",
                credit=1.05, exit_debit=0.25, cw_credit=1.85, cw_exit_debit=0.45)
    base.update(kw)
    return pd.DataFrame([base])


def test_price_both_widths_and_stale_exit():
    p = cl.price(_t(), _b30(), "15:00").set_index("strat")
    assert p.loc["C", "credit_late"] == 1.00 and p.loc["C", "debit_late"] == 0.20
    assert p.loc["C", "status"] == "ok" and p.loc["C", "risk_late"] == 400
    assert p.loc["CW", "credit_late"] == 1.80 and p.loc["CW", "debit_late"] == 0.40
    assert p.loc["CW", "exit_flags"] == "stale" and p.loc["CW", "status"] == "ok"


def test_cap_skip_and_width_cap():
    b = _b30()
    b["L5"][E] = [("15:00", 2.60, 5)]                                   # credit 0.40 -> risk $460 > $450
    b["L5"][X] = [("15:00", 0.00, 1)]
    b["S"][X] = [("15:00", 7.50, 1)]                                     # odd prints: debit 7.50 on a $5 spread
    p = cl.price(_t(), b, "15:00").set_index("strat")
    assert p.loc["C", "status"].startswith("skipped")
    assert p.loc["C", "debit_late"] == 5.0                               # capped at the width
    assert p.loc["CW", "debit_late"] == 7.4                              # under the $10 width: kept


def test_all_trades_keeps_unpriced_rows_at_the_close():
    b = _b30()
    del b["L10"]                                                         # CW's deeper put never traded
    priced = {"3:30 PM": cl.price(_t(), b, "15:00")}
    rows = pd.DataFrame(cl.all_trades(priced))
    cw = rows[(rows.strat == "CW") & (rows.cost == "real")].iloc[0]
    assert cw.n == 1 and cw.total == round((1.85 - 0.45) * 100 - 6)    # close-priced, real cost $0.03 x 2 legs
