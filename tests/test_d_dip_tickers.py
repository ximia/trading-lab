"""BACKLOG #13 study (D's dip on fewer tickers): dip entries/exits, pricing, the width cap on exit debits (offline)."""
from datetime import date, timedelta

import pandas as pd

from lab import d_dip_tickers as dd


def _frame(rsi):
    days = [date(2025, 3, 3) + timedelta(days=i) for i in range(len(rsi))]
    return pd.DataFrame({"day": days, "rsi2": rsi})


def test_dip_trades_one_position_and_hold():
    df = _frame([50, 20, 10, 40, 60, 25, 70, 80, 90])
    # enters at i=1 (20 < 30), the dip at i=2 is ignored while holding, sells 3 days later at i=4;
    # enters again at i=5 (25), sells at i=8
    assert dd.dip_trades(df, df.day.iloc[0], 30, 3) == [(1, 4), (5, 8)]
    assert dd.dip_trades(df, df.day.iloc[0], 15, 2) == [(2, 4)]
    assert dd.dip_trades(df, df.day.iloc[3], 30, 3) == [(5, 8)]          # nothing before the start day


def test_open_trade_at_the_end_is_not_counted():
    df = _frame([50, 50, 50, 20, 50])
    assert dd.dip_trades(df, df.day.iloc[0], 30, 3) == []


def _trade(**kw):
    base = dict(ticker="SPY", thr=30, hold=3, entry_day=date(2025, 3, 3), exit_day=date(2025, 3, 6), forced=False,
                expiration=date(2025, 3, 14), dte=11, S_entry=500.0, S_exit=480.0, vol_est=20.0,
                short_k=490, long_k=485, short_sym="S", long_sym="L")
    base.update(kw)
    return pd.DataFrame([base])


def _bars(s_in, l_in, s_out, l_out):
    e, x = date(2025, 3, 3), date(2025, 3, 6)
    return {"S": {e: {"c": s_in}, x: {"c": s_out}}, "L": {e: {"c": l_in}, x: {"c": l_out}}}


def test_price_costs_and_width_cap():
    p = dd.price(_trade(), _bars(3.00, 2.00, 1.00, 0.70)).iloc[0]
    assert p.status == "ok" and p.credit == 1.0 and p.exit_debit == 0.3
    assert p.pnl_real == round((1.0 - 0.3) * 100 - 6, 2) and p.pnl_doubled == round((1.0 - 0.3) * 100 - 12, 2)
    # leg closes printed at different times can make a $5 spread look like it costs $7.40 to close
    p = dd.price(_trade(), _bars(3.00, 2.00, 17.42, 10.00)).iloc[0]
    assert p.exit_debit == 5.0 and bool(p.debit_over_width) and p.pnl_real == round((1.0 - 5.0) * 100 - 6, 2)


def test_price_skips_over_cap_and_missing():
    assert dd.price(_trade(), _bars(1.00, 0.80, 0.5, 0.4)).iloc[0].status == "skipped (limit)"   # risk $480 > $450
    p = dd.price(_trade(), {"S": {date(2025, 3, 3): {"c": 3.0}}}).iloc[0]
    assert p.status == "no price"
