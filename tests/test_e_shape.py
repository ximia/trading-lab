"""Offline checks for lab/e_shape.py (BACKLOG #22): curve fitting, the live picker's logic, exits."""
from datetime import date, timedelta

from lab import e_shape as es

CV = dict(a=0.22, b=-0.10, c=0.05, d=0.004, n=40)
T = 45 / 365


def test_curve_is_recovered_from_trades_even_with_a_stale_print():
    pts = [(k, kind, es.price(630, k, T, kind, CV, 0.005), 20) for k in range(600, 662, 4) for kind in "CP"]
    pts[5] = (pts[5][0], pts[5][1], pts[5][2] * 1.15, 1)                 # one contract last traded hours ago
    fit = es.fit_curve(630, T, pts, 0.005)
    assert fit["n"] == len(pts) and fit["err"] < 0.02
    for k in (605, 630, 655):
        assert abs(es.vol_at(630, k, T, "P", fit) - es.vol_at(630, k, T, "P", CV)) < 0.002
    assert es.fit_curve(630, T, pts[:3]) is None


def test_picker_matches_the_live_rule_and_the_cap():
    ks = [float(k) for k in range(590, 680)]
    for kind in "CP":
        k60 = es.pick(630, T, kind, ks, CV, 0.60, 500, 0.005)
        k45 = es.pick(630, T, kind, ks, CV, 0.45, 500, 0.005)
        for kl, k, mid in (k60, k45):
            assert (mid + es.ENTRY_HALF) * 100 <= 500
            assert (k > kl) if kind == "C" else (k < kl)
            wider = k + 1 if kind == "C" else k - 1                       # one strike wider must break the cap
            m2 = es.price(630, kl, T, kind, CV, .005) - es.price(630, wider, T, kind, CV, .005)
            assert (m2 + es.ENTRY_HALF) * 100 > 500
        # the live shape costs a larger share of its width than a 0.45-delta one
        assert k60[2] / abs(k60[0] - k60[1]) > k45[2] / abs(k45[0] - k45[1])


def rows(path, exp_, d0):
    return [dict(CV, S=s, day=d0 + timedelta(days=n), expiration=exp_,
                 calls=";".join(str(k) for k in range(600, 690)), puts=";".join(str(k) for k in range(570, 660)))
            for n, s in path]


def test_exits_follow_the_live_rules_and_costs_are_charged():
    d0 = date(2026, 1, 5)
    exp_ = d0 + timedelta(days=46)
    up = es.run_trade(rows([(0, 630), (1, 635), (9, 665)], exp_, d0), "C", 0.50, 500)
    assert up["why"] == "take profit" and up["exit_value"] >= 1.5 * up["debit"]
    assert abs(up["pnl_doubled"] - ((up["exit_value"] - up["debit"]) * 100 - 12)) < 0.2
    dn = es.run_trade(rows([(0, 630), (3, 600)], exp_, d0), "C", 0.50, 500)
    assert dn["why"] == "stop" and dn["pnl_real"] < 0
    flat = es.run_trade(rows([(0, 630), (20, 631), (36, 632)], exp_, d0), "C", 0.50, 500)
    assert flat["why"] == "10 days left" and flat["held"] == 36
    none = es.run_trade([dict(rows([(0, 630)], exp_, d0)[0], n=2)], "C", 0.50, 500)
    assert none["status"] == "no price on entry day"


def test_weekly_entries_and_expirations():
    days = {date(2026, 1, 5) + timedelta(days=i) for i in range(80) if (date(2026, 1, 5) + timedelta(days=i)).weekday() < 5}
    wk = es.weeks(days - {date(2026, 1, 19)})
    assert wk[:3] == [date(2026, 1, 5), date(2026, 1, 12), date(2026, 1, 20)]    # Monday holiday -> Tuesday
    e = es.expirations(date(2026, 1, 5), days)
    assert e[0] == date(2026, 2, 20) and all(30 <= (x - date(2026, 1, 5)).days <= 60 for x in e)
    calls, puts = es.strikes("SPY", 690, 0.60, 46)
    assert len(calls) <= 51 and len(puts) <= 51
