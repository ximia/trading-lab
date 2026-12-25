"""Offline checks for the event-eve skip test (lab/event_eve.py, BACKLOG #21)."""
from datetime import date

import numpy as np
import pandas as pd

from lab.event_days import tagger
from lab.event_eve import VERSIONS, luck_p, table, verdict


def test_versions_come_from_the_event_tagger():
    days = list(pd.bdate_range("2026-12-01", "2026-12-11").date)
    ev = {"fomc": {date(2026, 12, 9)}, "cpi": {date(2026, 12, 10)}, "jobs": {date(2026, 12, 4)}}
    ev["any"] = ev["fomc"] | ev["cpi"] | ev["jobs"]
    t = tagger(days, ev)(date(2026, 12, 8))          # FOMC tomorrow, CPI in 2 days
    assert set(VERSIONS) <= set(t)
    assert t["any eve"] and t["fomc eve"] and not t["cpi eve"] and t["any next2"]
    assert not tagger(days, ev)(date(2026, 12, 2))["any eve"]


def test_luck_p_flags_a_set_of_only_losers_and_not_a_random_one():
    rng = np.random.default_rng(0)
    v = rng.normal(0.001, 0.01, 400)
    worst = np.zeros(400, dtype=bool)
    worst[np.argsort(v)[:30]] = True                  # the 30 worst trades: no random set is that bad
    assert luck_p(v, worst, draws=500) < 0.01
    rand = np.zeros(400, dtype=bool)
    rand[rng.choice(400, 30, replace=False)] = True
    assert luck_p(v, rand, draws=500) > 0.10           # a random set is not flagged as "unlucky"
    assert np.isnan(luck_p(v, np.zeros(400, dtype=bool), draws=10))


def test_table_and_verdict_rule():
    # build: skipped trades lose -> candidate; sectors and options agree -> PASS for every version
    n = 60
    base = {v: [i % 4 == 0 for i in range(n)] for v in VERSIONS}
    ret = [(-0.01 if i % 4 == 0 else 0.01) for i in range(n)]
    df = pd.DataFrame(dict(strat=["loose"] * n + ["wild"] * n, ret=ret * 2, **{v: x * 2 for v, x in base.items()}))
    tab = table(df, "ret", ["strat"], luck=True)
    assert set(tab.version) == set(VERSIONS)
    row = tab[(tab.strat == "loose") & (tab.version == "any eve")].iloc[0]
    assert row.n_skipped == 15 and row.pf_skipped == 0 and row.lift > 0.1 and row.luck_p < 0.01
    v = verdict(tab, tab, tab)
    assert (v.verdict == "PASS").all()
    # same data but the skipped trades WIN in the build period -> no candidate, FAIL
    df2 = df.assign(ret=[(0.02 if i % 4 == 0 else 0.005) for i in range(n)] * 2)
    v2 = verdict(table(df2, "ret", ["strat"]), tab, tab)
    assert (v2.verdict == "FAIL (build)").all()
