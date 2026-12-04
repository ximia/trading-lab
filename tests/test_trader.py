"""Offline tests for the GitHub Actions trader, checks and ledger (simulated Alpaca, no network).

    python -m pytest -q
"""
import csv
import os
from datetime import date

import pytest

from lab import checks, config as C, ledger, trader
from lab.broker import NotPaperError
from lab.data import load_csv
from lab.positions import spread_book
from lab.rsi2 import state, state_from_df
from tests.fake_broker import FakeAlpaca, trend_closes

TODAY = date(2026, 12, 14)          # a Monday; bars end Friday Dec 11


@pytest.fixture(autouse=True)
def in_tmp_repo(tmp_path, monkeypatch):
    os.makedirs(tmp_path / "ledger")
    os.makedirs(tmp_path / "notes")
    with open(tmp_path / ledger.PATH, "w", newline="") as f:
        csv.writer(f).writerow(ledger.COLUMNS)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(C, "FILL_STEPS", [("mid", 20), ("halfway", 10), ("natural", 10)])
    monkeypatch.delenv("NTFY_TOPIC", raising=False)


def dip_market(**kw):
    """Uptrend for all three; SPY drops 3% today -> classic and loose entry signals on SPY only."""
    up = trend_closes(420)
    live = {"SPY": up[-1] * 0.97, "QQQ": up[-1] * 1.002, "IWM": up[-1] * 1.002}
    return FakeAlpaca(today=TODAY, closes={"SPY": up, "QQQ": up, "IWM": up}, live_prices=live, **kw)


def run(fake, mode="live"):
    r = trader.Run(fake, mode, sleep=fake.sleep, now=fake.now)
    assert r.run()
    probs = r.problems + checks.run_checks(fake, r.orders, r.signals, r.today, r.trading_days, mode,
                                           actions=r.actions)
    return r, probs


def submits(fake):
    return [c for c in fake.calls if isinstance(c, tuple) and c[0] == "submit"]


# ---------------------------------------------------------------------- signals
def test_state_from_df_matches_csv_version():
    for v in ("classic", "loose"):
        a = state("data/spy_daily.csv" if os.path.exists("data/spy_daily.csv") else REPO_SPY, price=700,
                  start="2026-11-01", today=date(2026, 12, 4), version=v)
        b = state_from_df(load_csv(REPO_SPY), 700, "2026-11-01", date(2026, 12, 4), v)
        assert {k: a[k] for k in a if k != "symbol"} == {k: b[k] for k in b if k != "symbol"}


REPO_SPY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "spy_daily.csv")


# ---------------------------------------------------------------------- entries
def test_entry_signal_opens_all_three_strategies_with_right_contracts():
    fake = dip_market()
    r, probs = run(fake)
    book = spread_book(fake.orders(after=None))
    got = {(s["tag"], s["ticker"]): s for s in book["open"]}
    assert set(got) == {("rsi2ps", "SPY"), ("rsi2cs", "SPY"), ("bps", "SPY"), ("lps", "SPY")}
    assert got["rsi2ps", "SPY"]["kind"] == "put_credit" and got["rsi2ps", "SPY"]["width"] == 1
    assert got["rsi2cs", "SPY"]["kind"] == "call_debit" and got["rsi2cs", "SPY"]["width"] == 1
    assert got["bps", "SPY"]["width"] == 5 and got["lps", "SPY"]["width"] == 5
    for s in got.values():
        assert C.MIN_DTE <= (s["expiration"] - TODAY).days <= C.MAX_DTE
    # entry order: A (put, call), then C, then B
    order = [c[1].split("-")[0] for c in submits(fake)]
    assert order == ["rsi2ps", "rsi2cs", "bps", "lps"]
    # fill stepping: mid first, then -r1 halfway, -r2 natural (fake only fills at natural)
    reps = [c[1] for c in fake.calls if isinstance(c, tuple) and c[0] == "replace"]
    assert "bps-SPY-20261214-open-r1" in reps and "bps-SPY-20261214-open-r2" in reps
    # ledger: one row per spread, all checks clean
    rows = ledger.read()
    assert len(rows) == 4 and all(r["closed"] == "" for r in rows)
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []
    # short put delta near -0.30
    a = next(x for x in r.actions if x["strategy"] == "C")
    assert "short put delta -0.3" in a["detail"] or "short put delta -0.2" in a["detail"]


def test_dry_run_places_nothing_and_plans_everything():
    fake = dip_market()
    r, probs = run(fake, mode="dry-run")
    assert submits(fake) == []
    assert sum(1 for a in r.actions if a["result"].startswith("DRY RUN: would place")) == 4
    assert all(">" in a["price"] for a in r.actions)          # mid > halfway > natural plan
    text = trader.write_report(r, probs)
    assert "DRY RUN" in text and os.path.exists("runs/last_trader.json")


def test_manual_dry_run_does_not_block_the_scheduled_run():
    fake = dip_market(minutes_to_close=300)
    r = trader.Run(fake, "dry-run", force=True, sleep=fake.sleep, now=fake.now)
    assert r.run()
    trader.write_report(r, [])
    assert os.path.exists(f"runs/{TODAY}-trader-manual.md") and not os.path.exists("runs/last_trader.json")
    fake.elapsed = 270 * 60                       # later the same day, inside the window
    assert trader.Run(fake, "live", sleep=fake.sleep, now=fake.now).run()


def test_refuses_non_paper_account():
    fake = dip_market(paper=False)
    with pytest.raises(NotPaperError):
        trader.Run(fake, "live", sleep=fake.sleep, now=fake.now).run()
    assert submits(fake) == []


def test_outside_window_does_nothing():
    fake = dip_market(minutes_to_close=120)
    assert trader.Run(fake, "live", sleep=fake.sleep, now=fake.now).run() is False
    assert submits(fake) == []


def test_risk_limit_skips_entry_when_natural_too_poor(monkeypatch):
    # very wide quotes: natural credit on the $5 spreads falls under $0.50 -> risk over $450
    fake = dip_market(half_spread=0.9)
    r, probs = run(fake)
    res = {(a["strategy"], a["what"]): a["result"] for a in r.actions}
    assert "skipped" in res[("C", "open put credit spread")] or "unfilled" in res[("C", "open put credit spread")]
    book = spread_book(fake.orders(after=None))
    assert not any(s["tag"] in ("bps", "lps") for s in book["open"])
    assert fake.open_orders() == []                        # nothing left hanging


def test_open_risk_cap_for_strategy_a(monkeypatch):
    s = C.STRATEGIES[0]
    monkeypatch.setitem(s, "max_open_risk", 100)          # the put spread alone uses most of it
    fake = dip_market()
    r, _ = run(fake)
    res = {a["what"]: a["result"] for a in r.actions if a["strategy"] == "A"}
    assert res["open put credit spread"].startswith("filled")
    assert "open risk" in res["open call debit spread"]


def test_second_run_same_day_stops_after_report():
    fake = dip_market()
    r, probs = run(fake)
    trader.write_report(r, probs)
    fake.elapsed = 0
    assert trader.Run(fake, "live", sleep=fake.sleep, now=fake.now).run() is False


def test_no_double_entry_same_day():
    fake = dip_market()
    run(fake)
    n = len(submits(fake))
    fake.elapsed = 0
    r2, _ = run(fake)
    assert len(submits(fake)) == n
    assert all("skipped" in a["result"] for a in r2.actions)


# ---------------------------------------------------------------------- exits
def exit_market():
    """SPY: classic entry on Dec 10 (3% drop), today pops back above the 5-day average -> exit."""
    up = trend_closes(418)
    spy = up + [up[-1] * 0.97, up[-1] * 0.969]
    live = {"SPY": spy[-1] * 1.03, "QQQ": up[-1] * 1.002, "IWM": up[-1] * 1.002}
    return FakeAlpaca(today=TODAY, closes={"SPY": spy, "QQQ": up, "IWM": up}, live_prices=live)


def put_spread_legs(exp, k_short, k_long):
    s, l = f"SPY{exp:%y%m%d}P{k_short * 1000:08d}", f"SPY{exp:%y%m%d}P{k_long * 1000:08d}"
    return [{"symbol": s, "side": "sell", "position_intent": "sell_to_open"},
            {"symbol": l, "side": "buy", "position_intent": "buy_to_open"}], s, l


def test_exit_signal_closes_exact_legs_and_updates_ledger():
    fake = exit_market()
    legs, s, l = put_spread_legs(date(2026, 12, 23), 700, 695)
    fake.add_filled("bps-SPY-20261210-open-r2", legs, -1.20, "2026-12-10", {s: 3.40, l: 2.20})
    ledger.add_open({"opened": "2026-12-10", "strategy_tag": "bps", "ticker": "SPY",
                     "structure": "put credit spread", "qty": "1", "entry_price": "1.20 credit",
                     "max_risk_usd": "380", "account": "x", "order_ids": "bps-SPY-20261210-open-r2"})
    # loose (B) spread expiring in 2 trading days: closed even though B's rules still hold
    legs2, s2, l2 = put_spread_legs(date(2026, 12, 16), 705, 700)
    fake.add_filled("lps-SPY-20261210-open", legs2, -1.10, "2026-12-10", {s2: 3.00, l2: 1.90})
    r, probs = run(fake)
    closes = [c[1] for c in submits(fake) if "close" in c[1]]
    assert sorted(closes) == ["bps-SPY-20261214-close", "lps-SPY-20261214-close"]
    book = spread_book(fake.orders(after=None))
    assert book["open"] == []
    why = {a["strategy"]: a["detail"] for a in r.actions}
    assert "exit signal" in why["C"] and "expires in 2 trading days" in why["B"]
    row = next(x for x in ledger.read() if x["strategy_tag"] == "bps")
    closed = next(c for c in book["closed"] if c["tag"] == "bps")
    assert row["closed"] == "2026-12-14" and float(row["pnl_usd"]) == pytest.approx(closed["pnl_usd"])
    # lps open was never in the ledger: the close adds a full row and says so
    lrow = next(x for x in ledger.read() if x["strategy_tag"] == "lps")
    assert "open was missing" in lrow["notes"]
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_close_uses_exact_quantity_not_close_position():
    fake = exit_market()
    legs, s, l = put_spread_legs(date(2026, 12, 23), 700, 695)
    fake.add_filled("bps-SPY-20261210-open", legs, -1.20, "2026-12-10", {s: 3.40, l: 2.20})
    # another strategy holds the same strikes and must keep them (B's loose rules: still in trade)
    fake.add_filled("lps-SPY-20261210-open", legs, -1.20, "2026-12-10", {s: 3.40, l: 2.20})
    run(fake)
    book = spread_book(fake.orders(after=None))
    assert [(x["tag"], x["qty"]) for x in book["open"]] == [("lps", 1)]
    pos = {p["symbol"]: (float(p["qty"]), p["side"]) for p in fake.positions()}
    assert pos == {s: (1, "short"), l: (1, "long")}


# ---------------------------------------------------------------------- checks
def test_checks_catch_leftovers_and_position_mismatch():
    fake = dip_market()
    r, _ = run(fake)
    fake.orders_.append({"id": "x", "client_order_id": "bps-QQQ-20261214-open", "status": "new",
                         "filled_qty": "0", "legs": [], "limit_price": "-1.00"})
    fake.extra_positions["SPY261218P00650000"] = -1
    probs = checks.run_checks(fake, fake.orders(after=None), r.signals, r.today, r.trading_days, "live",
                              actions=r.actions)
    whats = " | ".join(p["what"] for p in probs)
    assert "Order still open" in whats and "SPY261218P00650000" in whats
    checks.write_alerts(probs, source="test")
    text = open(checks.ALERTS).read()
    assert "[high]" in text and "status: open" in text


def test_ledger_mismatch_is_flagged():
    fake = dip_market()
    r, _ = run(fake)
    rows = ledger.read()
    rows[0]["entry_price"] = "9.99 credit"
    ledger._write(rows, ledger.PATH)
    probs = checks.run_checks(fake, fake.orders(after=None), r.signals, r.today, r.trading_days, "live",
                              actions=r.actions)
    assert any("ledger entry" in p["what"] for p in probs)


def test_alerts_file_keeps_newest_first():
    checks.write_alerts([{"severity": "low", "what": "first", "evidence": ""}], source="t",
                        when=__import__("pandas").Timestamp("2026-12-14 12:00", tz="America/Los_Angeles"))
    checks.write_alerts([{"severity": "high", "what": "second", "evidence": ""}], source="t",
                        when=__import__("pandas").Timestamp("2026-12-15 12:00", tz="America/Los_Angeles"))
    text = open(checks.ALERTS).read()
    assert text.startswith("# Alerts") and text.index("] second") < text.index("] first")


# ---------------------------------------------------------------------- morning numbers
def test_morning_trigger_prices_match_the_signal_rules():
    from lab.morning import build, triggers
    bars = load_csv(REPO_SPY)
    today = date(2026, 12, 4)
    bars = bars[bars.day < today].reset_index(drop=True)
    tr = triggers(bars, today)
    lb = tr["loose_below"]
    assert state_from_df(bars, lb - 0.01, "2026-12-04", today, "loose")["entry_signal_today"]
    assert not state_from_df(bars, lb + 0.01, "2026-12-04", today, "loose")["entry_signal_today"]
    if tr["classic_range"]:
        lo, hi = tr["classic_range"]
        assert state_from_df(bars, (lo + hi) / 2, "2026-12-04", today, "classic")["entry_signal_today"]
    ex = tr["classic_exit_above"]
    r_hi = state_from_df(bars, ex + 0.01, "2026-12-04", today, "classic")
    assert r_hi["price_used"] > r_hi["sma5"]


def test_morning_message_builds(monkeypatch):
    from lab import morning
    from lab.morning import build
    monkeypatch.setattr(morning, "fetch_vix", lambda: 17.5)
    fake = dip_market()
    run(fake)                                          # opens spreads on the same fake
    fake.t0, fake.elapsed = fake.t0.replace(hour=13, minute=20), 0     # next morning-ish, 5:20 AM PT
    title, text = build(fake)
    print(text)
    assert title.startswith("Morning numbers") and "Open lab spreads" in text and "bps SPY" in text


# ---------------------------------------------------------------------- data refresh
NIGHT = __import__("pandas").Timestamp("2026-12-04 23:00", tz="UTC")


def test_refresh_keeps_old_file_when_download_looks_wrong():
    import shutil
    from lab import refresh
    os.makedirs("data", exist_ok=True)
    shutil.copy(REPO_SPY, "data/spy_daily.csv")
    full = load_csv(REPO_SPY)
    short = full.tail(100).copy()
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: short, now=NIGHT)
    assert rows[0][1] == "KEPT OLD" and len(load_csv("data/spy_daily.csv")) == len(full)
    bad = full.copy()
    bad["close"] = bad["close"] * 1.05
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: bad, now=NIGHT)
    assert rows[0][1] == "KEPT OLD" and "differ" in rows[0][2]
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: full, now=NIGHT)
    assert rows[0][1] == "OK" and probs == []
    assert list(load_csv("data/spy_daily.csv").columns[:7]) == list(full.columns[:7])


def test_mode_switch_file_and_variable(monkeypatch):
    monkeypatch.delenv("TRADER_MODE", raising=False)
    assert trader.default_mode() == "dry-run"                 # no file
    open(trader.MODE_FILE, "w").write("# comment\nlive\n")
    assert trader.default_mode() == "live"
    open(trader.MODE_FILE, "w").write("dry-run\n")
    assert trader.default_mode() == "dry-run"
    open(trader.MODE_FILE, "w").write("LIVE  # on\n")
    assert trader.default_mode() == "live"
    monkeypatch.setenv("TRADER_MODE", "dry-run")               # repo variable wins
    assert trader.default_mode() == "dry-run"
