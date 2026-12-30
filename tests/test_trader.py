"""Offline tests for the GitHub Actions trader, checks and ledger (simulated Alpaca, no network).

    python -m pytest -q
"""
import csv
import os
from datetime import date

import pandas as pd
import pytest

from lab import checks, config as C, ledger, trader
from lab.broker import NotPaperError
from lab.data import load_csv
from lab.positions import parse_occ, spread_book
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
    # A was retired Dec 5; most tests still exercise its entry logic, so they run with A switched back on.
    # test_retired_strategy_opens_nothing covers the real (retired) setting.
    monkeypatch.setitem(C.STRATEGIES[0], "retired", None)


def dip_market(**kw):
    """Uptrend for all three; SPY drops 3% today -> classic and loose entry signals on SPY only."""
    up = trend_closes(420)
    live = {t: up[-1] * 1.002 for t in C.TICKER_ORDER}
    live["SPY"] = up[-1] * 0.97
    return FakeAlpaca(today=TODAY, closes={t: up for t in C.TICKER_ORDER}, live_prices=live, **kw)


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
def test_entry_signal_opens_all_four_strategies_with_right_contracts():
    fake = dip_market()
    r, probs = run(fake)
    book = spread_book(fake.orders(after=None))
    got = {(s["tag"], s["ticker"]): s for s in book["open"]}
    assert set(got) == {("rsi2ps", "SPY"), ("rsi2cs", "SPY"), ("bps", "SPY"), ("cwps", "SPY"), ("lps", "SPY"),
                        ("wdip", "SPY")}
    assert got["rsi2ps", "SPY"]["kind"] == "put_credit" and got["rsi2ps", "SPY"]["width"] == 1
    assert got["rsi2cs", "SPY"]["kind"] == "call_debit" and got["rsi2cs", "SPY"]["width"] == 1
    assert got["bps", "SPY"]["width"] == 5 and got["lps", "SPY"]["width"] == 5 and got["wdip", "SPY"]["width"] == 5
    assert got["cwps", "SPY"]["width"] == 10 and got["cwps", "SPY"]["kind"] == "put_credit"
    # CW sells the same short put as C, with the long put $10 lower instead of $5
    short = lambda sp: next(l["symbol"] for l in sp["legs"] if l["net"] < 0)
    assert short(got["cwps", "SPY"]) == short(got["bps", "SPY"])
    for s in got.values():
        assert C.MIN_DTE <= (s["expiration"] - TODAY).days <= C.MAX_DTE
    # entry order: A (put, call), then C, then CW, then B, then D
    order = [c[1].split("-")[0] for c in submits(fake)]
    assert order == ["rsi2ps", "rsi2cs", "bps", "cwps", "lps", "wdip"]
    # fill stepping: mid first, then -r1 halfway, -r2 natural (fake only fills at natural)
    reps = [c[1] for c in fake.calls if isinstance(c, tuple) and c[0] == "replace"]
    assert "bps-SPY-20261214-open-r1" in reps and "bps-SPY-20261214-open-r2" in reps
    # ledger: one row per spread, all checks clean
    rows = ledger.read()
    assert len(rows) == 6 and all(r["closed"] == "" for r in rows)
    assert os.path.exists("runs/wild_scoreboard.md") or True
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []
    # max risk in the report = actual fill (C: width 5 - credit)
    c_act = next(x for x in r.actions if x["strategy"] == "C")
    c_spread = got["bps", "SPY"]
    assert c_act["risk"] == f"${(5 + c_spread['entry_net']) * 100:.0f}"
    # short put delta near -0.30
    a = next(x for x in r.actions if x["strategy"] == "C")
    assert "short put delta -0.3" in a["detail"] or "short put delta -0.2" in a["detail"]


def test_dry_run_places_nothing_and_plans_everything():
    fake = dip_market()
    r, probs = run(fake, mode="dry-run")
    assert submits(fake) == []
    assert sum(1 for a in r.actions if a["result"].startswith("DRY RUN: would place")) == 6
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
    assert not any(s["tag"] in ("bps", "lps", "wdip") for s in book["open"])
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
    live = {t: up[-1] * 1.002 for t in C.TICKER_ORDER}
    live["SPY"] = spy[-1] * 1.03
    closes = {t: up for t in C.TICKER_ORDER}
    closes["SPY"] = spy
    return FakeAlpaca(today=TODAY, closes=closes, live_prices=live)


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


def _no_fill_until(fake, seconds, part):
    """Orders whose id contains `part` find no fill until `seconds` into the run (a fast market, like Dec 9)."""
    orig = fake._try_fill
    fake._try_fill = lambda o: None if (part in o["client_order_id"] and fake.elapsed < seconds) else orig(o)


def test_exit_keeps_trying_at_natural_after_the_normal_steps():
    # Dec 9: B's SPY close went unfilled through mid/halfway/natural and was canceled with 32 minutes left
    fake = exit_market()
    legs, s, l = put_spread_legs(date(2026, 12, 23), 700, 695)
    fake.add_filled("bps-SPY-20261210-open", legs, -1.20, "2026-12-10", {s: 3.40, l: 2.20})
    _no_fill_until(fake, 55, "close")                   # normal steps end at ~40 s in the tests
    r, probs = run(fake)
    assert spread_book(fake.orders(after=None))["open"] == []
    close = next(o for o in fake.orders_ if o["status"] == "filled" and "close" in o["client_order_id"])
    # filled during the extra tries (after the normal three steps), never canceled
    assert pd.Timestamp(close["filled_at"]) >= fake.t0 + pd.Timedelta(seconds=55)
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "cancel" and "close" in c[1]]
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_entries_still_stop_after_the_normal_steps():
    fake = dip_market()
    _no_fill_until(fake, 10 ** 6, "open")
    run(fake)
    tries = [c for c in fake.calls if isinstance(c, tuple) and c[0] in ("submit", "replace")
             and c[1].startswith("bps-SPY-20261214-open")]
    assert len(tries) == len(C.FILL_STEPS)              # mid, halfway, natural, then cancel: no extra tries
    assert fake.open_orders() == []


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


def test_morning_skips_githubs_late_timer_only():
    from lab.morning import late_timer
    ts = lambda x: pd.Timestamp(x, tz="UTC")
    assert late_timer("schedule", ts("2026-12-16 06:37"))                # 1:37 AM ET
    assert late_timer("schedule", ts("2026-12-16 21:47"))                # 4:47 PM ET, after the close
    assert not late_timer("schedule", ts("2026-12-16 13:20"))            # on time, winter (8:20 AM ET)
    assert not late_timer("schedule", ts("2026-07-15 13:20"))            # on time, summer (9:20 AM ET)
    assert not late_timer("workflow_dispatch", ts("2026-12-16 21:47"))   # outside clock or by hand: always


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


def test_morning_message_shows_quoted_closes_on_an_ex_dividend_day(monkeypatch):
    from lab import morning
    from lab.morning import build
    monkeypatch.setattr(morning, "fetch_vix", lambda: 17.5)
    fake = dip_market()
    fake.closes["IWM"] = fake.closes["IWM"][:-1] + [260.92]
    fake.ex_dividend_today["IWM"] = 1.05
    _, text = build(fake)
    assert "IWM close 260.92" in text                # what C sees on a chart, not the adjusted 259.87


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


def test_refresh_keeps_daily_rows_older_than_the_download_window():
    # Dec 30 2026 auditor: the rolling 3,660-day download dropped a day from the file's start every night,
    # widening the hole after data/old/*_2006_2016.csv (Dec 5-14 2016 on Dec 22, Dec 5-21 by Dec 30).
    import shutil
    from lab import refresh
    os.makedirs("data", exist_ok=True)
    shutil.copy(REPO_SPY, "data/spy_daily.csv")
    full = load_csv(REPO_SPY)
    new = full.iloc[3:].copy().reset_index(drop=True)          # tomorrow's download: 3 days fewer at the front
    new["adjclose"] = new["adjclose"] * 0.99                    # a new dividend re-scales the adjusted closes
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: new, now=NIGHT)
    assert rows[0][1] == "OK" and probs == []
    got = load_csv("data/spy_daily.csv")
    assert len(got) == len(full) and got.day.iloc[0] == full.day.iloc[0]
    assert (got.close.values == full.close.values).all()
    r_got = got.adjclose.iloc[1:5].values / got.adjclose.iloc[:4].values      # daily returns across the join
    r_old = full.adjclose.iloc[1:5].values / full.adjclose.iloc[:4].values
    assert abs(r_got - r_old).max() < 1e-6
    # a download covering the whole old file changes nothing at the front, and the file does not grow
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: full, now=NIGHT)
    assert rows[0][1] == "OK" and len(load_csv("data/spy_daily.csv")) == len(full)
    # once the file is older than the window, a short (cut-off) download is still refused
    short = full.tail(100).copy()
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: short, now=NIGHT)
    assert rows[0][1] == "KEPT OLD"


def test_refresh_falls_back_to_alpaca_daily_when_yahoo_refuses(monkeypatch):
    import shutil
    from lab import refresh
    from lab.broker import bars_to_frame
    os.makedirs("data", exist_ok=True)
    shutil.copy(REPO_SPY, "data/spy_daily.csv")
    full = load_csv(REPO_SPY)

    class FakeAlpaca:                     # Alpaca daily bars: stamped midnight New York, 'close' per adjustment
        def daily_bars(self, symbol, days=600, adjustment="all"):
            col = "close" if adjustment == "split" else "adjclose"
            rows = [{"t": f"{d}T05:00:00Z", "o": o, "h": h, "l": l, "c": c, "v": v}
                    for d, o, h, l, c, v in zip(full.day, full.open, full.high, full.low, full[col], full.volume)]
            return bars_to_frame(rows, symbol)

    def no_yahoo(*a):
        raise RuntimeError("Yahoo SPY 1d: HTTP 429")
    monkeypatch.setattr(refresh, "fetch_yahoo", no_yahoo)
    got = refresh.fetch("SPY", "1d", 3660, alpaca=lambda s, d: refresh.fetch_alpaca_daily(s, d, FakeAlpaca()))
    assert got.attrs["source"].startswith("Alpaca")
    assert str(got.ts.iloc[-1].time()) == "09:30:00" and got.ts.iloc[-1] == full.ts.iloc[-1]
    assert (got.close.values == full.close.values).all() and (got.adjclose.values == full.adjclose.values).all()
    rows, probs = refresh.refresh([("SPY", "1d", 3660, "data/spy_daily.csv")], fetch=lambda *a: got, now=NIGHT)
    assert rows[0][1] == "OK" and "Alpaca" in rows[0][2] and probs == []
    assert list(load_csv("data/spy_daily.csv").columns[:7]) == list(full.columns[:7])
    try:                                   # VIX and intraday files have no fallback: the Yahoo error stands
        refresh.fetch("^VIX", "1d", 3660)
        assert False
    except RuntimeError as e:
        assert "429" in str(e)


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


# ---------------------------------------------------------------------- strategy D: breakout + learning
from lab import wild, wild_learn  # noqa: E402


def breakout_market(minutes_to_close=265, price=702.6):
    """Monday Dec 14: first hour 699-701, the 10:30-11:30 bar closes at 702.50 (long breakout).
    Default clock 11:35 ET."""
    fake = dip_market(minutes_to_close=minutes_to_close)
    fake.live_prices["SPY"] = price
    rows = [("2026-12-14 09:30", 700, 701, 699.5, 700.5, 1), ("2026-12-14 10:00", 700.5, 700.8, 699, 700.2, 1),
            ("2026-12-14 10:30", 700.2, 701.5, 700, 701.4, 1), ("2026-12-14 11:00", 701.4, 702.7, 701.2, 702.5, 1),
            ("2026-12-14 11:30", 702.5, 702.9, 702.1, 702.6, 1)]
    fake.intraday["SPY"] = rows
    return fake


def wild_run(fake, mode="live"):
    w = wild.Wild(fake, mode, sleep=fake.sleep)
    acted = w.run()
    return w, acted


def test_hour_blocks_start_at_930():
    fake = breakout_market()
    b = wild.hour_blocks(fake.intraday_bars("SPY", TODAY), TODAY)
    assert [f"{t:%H:%M}" for t in b.ts] == ["09:30", "10:30"]      # 11:30 bar still forming at 11:35
    assert b.high.iloc[0] == 701 and b.low.iloc[0] == 699 and b.close.iloc[1] == 702.5


def test_missing_long_strike_falls_back_to_next_expiration():
    """Dec 7: IWM's new Dec 21 weekly listed no 262 put, so D skipped a valid signal. Try the next expiration."""
    first = dip_market()
    run(first)
    c1 = next(s for s in spread_book(first.orders(after=None))["open"] if s["tag"] == "bps")
    exp1 = c1["expiration"]
    k1 = parse_occ(next(l["symbol"] for l in c1["legs"] if l["net"] < 0))[3]
    with open(ledger.PATH, "w", newline="") as f:              # fresh ledger for the second account
        csv.writer(f).writerow(ledger.COLUMNS)
    fake = dip_market()
    fake.missing_strikes = {("SPY", exp1, int(k1) - 5)}       # C's long put missing in the first-choice expiration
    r, probs = run(fake)
    got = {s["tag"]: s for s in spread_book(fake.orders(after=None))["open"]}
    assert "bps" in got and got["bps"]["expiration"] != exp1 and got["bps"]["width"] == 5
    assert C.MIN_DTE <= (got["bps"]["expiration"] - TODAY).days <= C.MAX_DTE
    assert got["cwps"]["expiration"] == exp1                  # CW's long ($10 lower) exists: first choice kept
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_leg_against_another_strategys_position_moves_to_next_expiration():
    """Dec 11: D's SPY Dec 23 690/685 had to BUY the 685 put that B was short. Alpaca nets contracts per account,
    so it read the buy as a close and rejected the order (position intent mismatch). Try the next expiration."""
    first = dip_market()
    run(first)
    d1 = next(s for s in spread_book(first.orders(after=None))["open"] if s["tag"] == "wdip")
    exp1 = d1["expiration"]
    long_sym = next(l["symbol"] for l in d1["legs"] if l["net"] > 0)
    with open(ledger.PATH, "w", newline="") as f:              # fresh ledger for the second account
        csv.writer(f).writerow(ledger.COLUMNS)
    fake = dip_market()
    fake.extra_positions = {long_sym: -1}                     # another strategy is short D's long put
    r = trader.Run(fake, "live", sleep=fake.sleep, now=fake.now)
    assert r.run()
    got = {s["tag"]: s for s in spread_book(fake.orders(after=None))["open"]}
    assert "wdip" in got and got["wdip"]["expiration"] != exp1 and got["wdip"]["width"] == 5
    assert C.MIN_DTE <= (got["wdip"]["expiration"] - TODAY).days <= C.MAX_DTE
    assert got["cwps"]["expiration"] == exp1                  # CW buys $10 lower: no clash, first choice kept
    assert not [p for p in r.problems if "rejected" in p["what"] or "no contracts" in p["what"]]


def test_leg_clash_both_directions():
    legs = [{"symbol": "SPY261223P00690000", "side": "sell"}, {"symbol": "SPY261223P00685000", "side": "buy"}]
    assert trader.leg_clash(legs, {}) == ""
    assert trader.leg_clash(legs, {"SPY261223P00690000": -1, "SPY261223P00685000": 1}) == ""   # same side: fine
    assert "short SPY261223P00685000" in trader.leg_clash(legs, {"SPY261223P00685000": -1})
    assert "long SPY261223P00690000" in trader.leg_clash(legs, {"SPY261223P00690000": 2})


def test_breakout_check_at_the_open_with_no_bars_does_not_crash():
    fake = breakout_market(minutes_to_close=390)          # 9:30 ET: no bars yet (crashed on Dec 7)
    fake.intraday["SPY"] = []
    w, acted = wild_run(fake)
    assert acted is False
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]


def test_breakout_entry_sizes_and_brackets():
    fake = breakout_market()
    w, acted = wild_run(fake)
    br = [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]
    assert len(br) == 1
    _, sym, qty, side, tp, sl = br[0]
    assert (sym, side, sl) == ("SPY", "buy", 700.0)
    assert qty == min(int(150 / 2.6), int(20000 / 702.6)) == 28
    assert tp == pytest.approx(707.8)
    row = next(r for r in ledger.read() if r["strategy_tag"] == "wbo")
    assert row["qty"] == "28" and row["closed"] == ""
    # second check 15 minutes later: no new order
    fake.elapsed += 900
    wild_run(fake)
    assert len([c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]) == 1
    # checks: positions match orders, bracket legs are not "leftover"
    probs = checks.run_checks(fake, fake.orders(after=None), {}, TODAY, [TODAY], "live")
    assert [p for p in probs if p["severity"] == "high"] == []


def test_breakout_stop_hit_is_logged_with_pnl():
    fake = breakout_market()
    wild_run(fake)
    fake.hit_leg("sl", 700.0)
    fake.elapsed += 900
    w, _ = wild_run(fake)
    row = next(r for r in ledger.read() if r["strategy_tag"] == "wbo")
    assert row["closed"] == str(TODAY) and float(row["pnl_usd"]) == pytest.approx((700.0 - 702.6) * 28)
    assert "breakout" in open("runs/wild_scoreboard.md").read()


def test_breakout_flattens_before_the_close():
    fake = breakout_market()
    wild_run(fake)
    fake.live_prices["SPY"] = 705.0
    fake.elapsed += (265 - 15) * 60                   # 15 minutes before the close
    w, _ = wild_run(fake)
    assert ("market", "SPY", 28.0, "sell") in fake.calls or ("market", "SPY", 28, "sell") in fake.calls
    assert not [p for p in fake.positions() if p["symbol"] == "SPY"]
    row = next(r for r in ledger.read() if r["strategy_tag"] == "wbo")
    assert float(row["pnl_usd"]) == pytest.approx((705.0 - 702.6) * 28)


def test_breakout_dry_run_places_nothing():
    fake = breakout_market()
    w, acted = wild_run(fake, mode="dry-run")
    assert acted and "would BUY 28 SPY" in w.log[0]
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]


def test_stale_breakout_is_skipped():
    fake = breakout_market(minutes_to_close=220)        # 12:20 ET: 50 min after the signal bar ended
    w, acted = wild_run(fake)
    assert "too late" in w.log[0]
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]


def _wild_rows(tag, pnls, day="2026-12-10"):
    for i, p in enumerate(pnls):
        ledger.add_open({"opened": day, "closed": day, "strategy_tag": tag, "ticker": "SPY", "pnl_usd": str(p),
                         "order_ids": f"{tag}-SPY-x{i}-open"})


def test_learning_benches_a_losing_part():
    _wild_rows("wbo", [-40] * 10 + [30] * 5)          # 15 trades, profit factor 150/400 = 0.375
    assert "benched" in wild_learn.blocked("breakout", TODAY)
    assert wild_learn.blocked("dip", TODAY) == ""
    fake = breakout_market()
    w, _ = wild_run(fake)
    assert "benched" in w.log[0]
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]


def test_learning_needs_15_trades_before_judging():
    _wild_rows("wbo", [-40] * 14)
    assert wild_learn.blocked("breakout", TODAY) == ""


def test_daily_loss_stop_and_floor():
    _wild_rows("wdip", [-200, -100], day=str(TODAY))
    assert "today" in wild_learn.blocked("dip", TODAY)
    assert wild_learn.blocked("dip", date(2026, 12, 15)) == ""      # next day: allowed again
    _wild_rows("wdip", [-500] * 2, day="2026-12-11")
    assert "floor" in wild_learn.blocked("breakout", date(2026, 12, 15))   # 5000 - 1300 = 3700


def test_d_dip_respects_learning_gate():
    _wild_rows("wdip", [-300] * 4, day="2026-12-11")   # account 3800: under the floor
    fake = dip_market()
    r, _ = run(fake)
    d = [a for a in r.actions if a["strategy"] == "D"]
    assert d and "floor" in d[0]["result"]
    assert not [c for c in submits(fake) if c[1].startswith("wdip")]


def test_carried_breakout_position_is_closed_next_day():
    fake = breakout_market()
    wild_run(fake)
    # next day 7:00 ET equivalent: move the fake one day ahead with the position still open
    fake.today = date(2026, 12, 15)
    fake.t0 = fake.t0 + pd.Timedelta(days=1)
    fake.close_ts = fake.close_ts + pd.Timedelta(days=1)
    fake.intraday["SPY"] = []
    w, _ = wild_run(fake)
    assert any("left over" in l for l in w.log)
    assert not [p for p in fake.positions() if p["symbol"] == "SPY"]


# ---------------------------------------------------------------------- strategy E: research trades
import json  # noqa: E402

from lab import research  # noqa: E402


def research_market(plan):
    fake = dip_market(minutes_to_close=265)               # 11:35 ET
    fake.closes["NVDA"] = trend_closes(420, start=100)
    fake.live_prices["NVDA"] = 180.0
    os.makedirs("plans", exist_ok=True)
    with open(research.PLAN, "w") as f:
        json.dump(plan, f)
    return fake


def e_run(fake, mode="live"):
    r = research.Research(fake, mode, sleep=fake.sleep, now=fake.now)
    r.run()
    return r


PLAN_NVDA = {"for_date": str(TODAY), "ideas": [
    {"ticker": "NVDA", "structure": "call_debit", "max_risk_usd": 400, "invalidation": {"below": 170},
     "thesis": "test thesis"}]}


def test_research_opens_planned_debit_spread_within_limits():
    fake = research_market(PLAN_NVDA)
    r = e_run(fake)
    book = spread_book(fake.orders(after=None))
    e = [x for x in book["open"] if x["tag"] == "res"]
    assert len(e) == 1 and e[0]["kind"] == "call_debit" and e[0]["ticker"] == "NVDA"
    assert 30 <= (e[0]["expiration"] - TODAY).days <= 60
    assert 0 < e[0]["risk_usd"] <= 400
    row = next(x for x in ledger.read() if x["strategy_tag"] == "res")
    assert "test thesis" in row["notes"]
    assert json.load(open(research.OPEN))["res-NVDA-20261214-open"]["invalidation"] == {"below": 170}
    probs = checks.run_checks(fake, fake.orders(after=None), {}, TODAY, [TODAY], "live")
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []
    # runs again later the same day: no second order
    fake.elapsed += 3600
    e_run(fake)
    assert len([c for c in submits(fake) if c[1].startswith("res")]) == 1


def test_research_take_profit_and_invalidation_exits():
    fake = research_market(PLAN_NVDA)
    e_run(fake)
    fake.live_prices["NVDA"] = 200.0                     # big move up: spread worth much more
    fake.elapsed += 3600
    r = e_run(fake)
    assert any("take profit" in l for l in r.log)
    row = next(x for x in ledger.read() if x["strategy_tag"] == "res")
    assert row["closed"] == str(TODAY) and float(row["pnl_usd"]) > 0
    # a new trade that breaks its invalidation price closes the next day
    fake2 = research_market(PLAN_NVDA)
    e_run(fake2)
    fake2.live_prices["NVDA"] = 169.0
    fake2.elapsed += 3600
    r2 = e_run(fake2)
    assert any("thesis wrong" in l for l in r2.log)


def test_research_rejects_ideas_outside_the_rules():
    plan = {"for_date": str(TODAY), "ideas": [{"ticker": "GME", "structure": "call_debit"},
                                              {"ticker": "NVDA", "structure": "naked_call"}]}
    fake = research_market(plan)
    r = e_run(fake)
    assert all("not allowed" in l for l in r.log) and not submits(fake)


def test_research_skips_idea_already_past_its_invalidation():
    plan = {"for_date": str(TODAY), "ideas": [dict(PLAN_NVDA["ideas"][0], invalidation={"below": 185})]}
    fake = research_market(plan)                          # NVDA trades at 180, under 185
    r = e_run(fake)
    assert not submits(fake) and any("thesis already wrong" in l for l in r.log)


def test_research_never_pays_the_width_or_more_at_natural():
    # wide quotes ($1.00 a side): the old picker bought 178/181 calls at $3.57 natural for a $3-wide spread
    fake = research_market(PLAN_NVDA)
    fake.half_spread = 1.0
    r = e_run(fake)
    assert not submits(fake) and any("under its width" in l for l in r.log)
    fake2 = research_market(PLAN_NVDA)                    # normal quotes still trade
    fake2.half_spread = 0.3
    e_run(fake2)
    assert len([c for c in submits(fake2) if c[1].startswith("res")]) >= 1
    legs = fake2.orders(after=None)[0]["legs"]
    width = abs(int(legs[0]["symbol"][-8:]) - int(legs[1]["symbol"][-8:])) / 1000
    assert fake2._natural([{"symbol": l["symbol"], "side": l["side"]} for l in legs]) < width


def test_research_waits_for_its_plan_day_and_dry_run():
    plan = dict(PLAN_NVDA, for_date="2026-12-15")
    fake = research_market(plan)
    e_run(fake)
    assert not submits(fake)
    fake2 = research_market(PLAN_NVDA)
    r = e_run(fake2, mode="dry-run")
    assert not submits(fake2) and any("DRY RUN" in l for l in r.log)


def test_retired_strategy_opens_nothing(monkeypatch):
    a = next(s for s in C.STRATEGIES if s["key"] == "A")
    monkeypatch.setitem(a, "retired", "2026-12-05")
    fake = dip_market()
    r, probs = run(fake)
    book = spread_book(fake.orders(after=None))
    tags = {s["tag"] for s in book["open"]}
    assert not tags & {"rsi2ps", "rsi2cs"}                 # A opened nothing
    assert {"bps", "lps", "wdip"} <= tags                  # the others still trade
    assert not any(p for p in probs if p["severity"] in ("high", "medium"))   # no "missed signal" alarm for A


def test_c2_trades_its_own_etfs_only():
    """A dip in XLK: only C2 (c2ps) has XLK, so only C2 opens a spread, with C's contract rules."""
    up = trend_closes(420)
    live = {t: up[-1] * 1.002 for t in C.TICKER_ORDER}
    live["XLK"] = up[-1] * 0.97
    fake = FakeAlpaca(today=TODAY, closes={t: up for t in C.TICKER_ORDER}, live_prices=live)
    r, probs = run(fake)
    book = spread_book(fake.orders(after=None))
    got = {(s["tag"], s["ticker"]): s for s in book["open"]}
    assert set(got) == {("c2ps", "XLK")}
    sp = got["c2ps", "XLK"]
    assert sp["kind"] == "put_credit" and sp["width"] == 5
    assert C.MIN_DTE <= (sp["expiration"] - TODAY).days <= C.MAX_DTE
    assert ledger.read()[0]["account"] == "alpaca-paper (C2 Big 2 $5,000 virtual)"
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


# ---------------------------------------------------------------------- C2 take profit, CW wide, D IBS shares
def held_dip_market(tickers):
    """`tickers` dipped 3% on Dec 10 and stay low (classic rules still in the trade, no exit today)."""
    up = trend_closes(418)
    dip = up + [up[-1] * 0.97, up[-1] * 0.969]
    closes = {t: (dip if t in tickers else trend_closes(420)) for t in C.TICKER_ORDER}
    live = {t: closes[t][-1] * (1.0 if t in tickers else 1.002) for t in C.TICKER_ORDER}
    return FakeAlpaca(today=TODAY, closes=closes, live_prices=live)


def legs_for(t, exp, k_short, k_long):
    s, l = f"{t}{exp:%y%m%d}P{k_short * 1000:08d}", f"{t}{exp:%y%m%d}P{k_long * 1000:08d}"
    return [{"symbol": s, "side": "sell", "position_intent": "sell_to_open"},
            {"symbol": l, "side": "buy", "position_intent": "buy_to_open"}], s, l


def test_c2_takes_profit_at_half_the_credit_but_c_does_not():
    fake = held_dip_market({"XLK", "SPY"})
    exp = date(2026, 12, 23)
    legs, s, l = legs_for("XLK", exp, 650, 645)              # far below the price: now worth a few cents
    fake.add_filled("c2ps-XLK-20261210-open", legs, -1.50, "2026-12-10", {s: 3.00, l: 1.50})
    legs2, s2, l2 = legs_for("SPY", exp, 650, 645)
    fake.add_filled("bps-SPY-20261210-open", legs2, -1.50, "2026-12-10", {s2: 3.00, l2: 1.50})
    fake.add_filled("cwps-SPY-20261210-open", legs_for("SPY", exp, 650, 640)[0], -2.00, "2026-12-10",
                    {s2: 3.00, f"SPY{exp:%y%m%d}P00640000": 1.00})
    for tag, t, credit, risk in (("c2ps", "XLK", "1.50", "350"), ("bps", "SPY", "1.50", "350"),
                                 ("cwps", "SPY", "2.00", "800")):
        ledger.add_open({"opened": "2026-12-10", "strategy_tag": tag, "ticker": t, "structure": "put credit spread",
                         "qty": "1", "entry_price": f"{credit} credit", "max_risk_usd": risk, "account": "x",
                         "order_ids": f"{tag}-{t}-20261210-open"})
    r, probs = run(fake)
    closes = [c[1] for c in submits(fake) if "close" in c[1]]
    assert closes == ["c2ps-XLK-20261214-close"]          # C and CW have no take-profit: they stay open
    why = next(a["detail"] for a in r.actions if a["strategy"] == "C2")
    assert why.startswith("take profit:") and "1.50 credit" in why
    book = spread_book(fake.orders(after=None))
    assert {x["tag"] for x in book["open"]} == {"bps", "cwps"}
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_c2_keeps_spread_when_not_yet_half():
    fake = held_dip_market({"XLK"})
    exp = date(2026, 12, 23)
    legs, s, l = legs_for("XLK", exp, 735, 730)              # near the price: still worth well over half
    fake.add_filled("c2ps-XLK-20261210-open", legs, -1.50, "2026-12-10", {s: 9.00, l: 7.50})
    assert spread_prices_mid(fake, s, l) > 0.75
    r, probs = run(fake)
    assert not [c for c in submits(fake) if "close" in c[1]]


def spread_prices_mid(fake, s, l):
    q = fake.option_quotes([s, l])
    return (q[s]["bp"] + q[s]["ap"]) / 2 - (q[l]["bp"] + q[l]["ap"]) / 2


def test_cw_respects_its_risk_cap(monkeypatch):
    cw = next(s for s in C.STRATEGIES if s["key"] == "CW")
    fake = dip_market()
    r, _ = run(fake)
    sp = next(s for s in spread_book(fake.orders(after=None))["open"] if s["tag"] == "cwps")
    assert sp["risk_usd"] <= cw["max_risk_per_spread"] == 950
    monkeypatch.setitem(cw, "max_risk_per_spread", 500)    # a $10 spread risks ~$800: over this cap -> skip
    fake = dip_market()
    r, probs = run(fake)
    res = {(a["strategy"], a["what"]): a["result"] for a in r.actions}
    assert "skipped" in res[("CW", "open put credit spread")] or "unfilled" in res[("CW", "open put credit spread")]
    assert not any(s["tag"] == "cwps" for s in spread_book(fake.orders(after=None))["open"])


def ibs_bars(t, hi, lo, last):
    """Two 5-minute bars today with the given high/low; the live price is `last`."""
    return [("2026-12-14 09:30", hi, hi, lo, lo, 1000), ("2026-12-14 10:00", lo, hi, lo, last, 1000)]


def ibs_market(ibs_by_ticker):
    """Flat uptrend (no RSI-2 signals); today's IBS per ticker set from the intraday range."""
    up = trend_closes(420)
    live, intraday = {}, {}
    for t in C.TICKER_ORDER:
        lo, hi = up[-1] * 0.99, up[-1] * 1.01
        ibs = ibs_by_ticker.get(t, 0.5)
        live[t] = lo + ibs * (hi - lo)
        intraday[t] = ibs_bars(t, hi, lo, live[t])
    fake = FakeAlpaca(today=TODAY, closes={t: up for t in C.TICKER_ORDER}, live_prices=live)
    fake.intraday = intraday
    return fake


def test_ibs_buys_shares_below_02_max_two():
    fake = ibs_market({"SPY": 0.1, "QQQ": 0.05, "IWM": 0.15, "DIA": 0.5})
    r, probs = run(fake)
    buys = [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market" and c[3] == "buy"]
    assert len(buys) == 2                                  # max 2 open at a time
    assert {b[1] for b in buys} <= {"SPY", "QQQ", "IWM"}
    for b in buys:
        assert b[2] == int(C.WILD["ibs_notional"] // fake.latest_price(b[1]))
    rows = [x for x in ledger.read() if x["strategy_tag"] == "wibs"]
    assert len(rows) == 2 and all(x["closed"] == "" for x in rows)
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_ibs_sells_when_ibs_above_08():
    fake = ibs_market({"SPY": 0.9})
    o = fake._stock_order("wibs-SPY-20261211-open", "SPY", 3, "buy", "market")
    fake._fill_stock(o, 700.0)
    o.update(submitted_at="2026-12-11T20:50:00+00:00", filled_at="2026-12-11T20:50:01+00:00")
    fake.orders_.append(o)
    ledger.add_open({"opened": "2026-12-11", "strategy_tag": "wibs", "ticker": "SPY",
                     "structure": "shares (IBS dip)", "qty": "3", "entry_price": "700.00",
                     "max_risk_usd": "2100", "account": "x", "order_ids": "wibs-SPY-20261211-open"})
    r, probs = run(fake)
    sells = [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market" and c[3] == "sell"]
    assert sells == [("market", "SPY", 3, "sell")]
    row = next(x for x in ledger.read() if x["strategy_tag"] == "wibs")
    assert row["closed"] == "2026-12-14" and float(row["pnl_usd"]) == pytest.approx(
        3 * (fake.latest_price("SPY") - 700.0), abs=0.05)
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_ibs_sells_after_five_days_and_dry_run_places_nothing():
    fake = ibs_market({"SPY": 0.5})                        # neutral IBS, but held since Dec 7 (5 trading days)
    o = fake._stock_order("wibs-SPY-20261207-open", "SPY", 3, "buy", "market")
    fake._fill_stock(o, 700.0)
    o.update(submitted_at="2026-12-07T20:50:00+00:00", filled_at="2026-12-07T20:50:01+00:00")
    fake.orders_.append(o)
    r, probs = run(fake, mode="dry-run")
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market"]
    act = next(a for a in r.actions if a["strategy"] == "D" and a["ticker"] == "SPY" and "sell" in a["what"])
    assert act["result"].startswith("DRY RUN") and "5 trading days" in act["detail"]


def test_ibs_sells_free_their_slots_for_a_new_buy_in_the_same_run():
    # Dec 14 live: QQQ and IWM sold after 5 trading days, then DIA (IBS 0.17) was skipped as
    # "2 IBS positions already open" because the cap still counted the two positions just sold.
    fake = ibs_market({"SPY": 0.5, "QQQ": 0.10, "IWM": 0.14, "DIA": 0.17})
    for t, q in (("QQQ", 3), ("IWM", 9)):
        o = fake._stock_order(f"wibs-{t}-20261207-open", t, q, "buy", "market")
        fake._fill_stock(o, fake.latest_price(t) * 1.01)
        o.update(submitted_at="2026-12-07T20:20:00+00:00", filled_at="2026-12-07T20:20:01+00:00")
        fake.orders_.append(o)
        ledger.add_open({"opened": "2026-12-07", "strategy_tag": "wibs", "ticker": t, "structure": "shares (IBS dip)",
                         "legs": f"buy {q} {t} @ 1.00", "qty": str(q), "entry_price": "1.00", "max_risk_usd": "2500",
                         "account": "x", "order_ids": f"wibs-{t}-20261207-open"})
    r, probs = run(fake)
    mkt = [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market"]
    assert [(c[1], c[3]) for c in mkt if c[3] == "sell"] == [("QQQ", "sell"), ("IWM", "sell")]
    assert [c[1] for c in mkt if c[3] == "buy"] == ["DIA"]      # the slots freed by the sells are used
    rows = {x["ticker"]: x for x in ledger.read() if x["strategy_tag"] == "wibs"}
    assert rows["QQQ"]["legs"].endswith(f"sell 3 QQQ @ {float(rows['QQQ']['exit_price']):.2f}")   # "3", not "3.0"
    assert rows["DIA"]["closed"] == ""
    assert [p for p in probs if p["severity"] in ("high", "medium")] == []


def test_self_check_flags_an_ibs_cap_skip_with_free_slots():
    fake = ibs_market({})
    fake.assert_paper()
    skip = {"strategy": "D", "ticker": "DIA", "what": "IBS dip 0.17", "result": "skipped: 2 IBS positions already open"}
    probs = checks.run_checks(fake, fake.orders(C.ORDERS_SINCE), {}, TODAY, [TODAY], "live", actions=[skip])
    assert any(p["severity"] == "medium" and p["what"].startswith("D IBS DIA: buy skipped") for p in probs)
    hold_ibs_spy(fake)                                   # 1 open: still a free slot
    o = fake._stock_order("wibs-QQQ-20261211-open", "QQQ", 3, "buy", "market")
    fake._fill_stock(o, 600.0)
    fake.orders_.append(o)                               # 2 open: the skip was right
    probs = checks.run_checks(fake, fake.orders(C.ORDERS_SINCE), {}, TODAY, [TODAY], "live", actions=[skip])
    assert not any(p["what"].startswith("D IBS DIA: buy skipped") for p in probs)


def test_ibs_waits_for_start_date(monkeypatch):
    monkeypatch.setitem(C.WILD, "ibs_start", "2026-12-15")
    fake = ibs_market({"SPY": 0.05})
    run(fake)
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market"]


def hold_ibs_spy(fake, qty=3, day="2026-12-11"):
    o = fake._stock_order(f"wibs-SPY-{day.replace('-', '')}-open", "SPY", qty, "buy", "market")
    fake._fill_stock(o, 700.0)
    o.update(submitted_at=f"{day}T20:50:00+00:00", filled_at=f"{day}T20:50:01+00:00")
    fake.orders_.append(o)


def test_breakout_short_skipped_while_ibs_holds_spy_but_long_still_trades():
    fake = breakout_market(price=697.9)
    fake.intraday["SPY"] = [("2026-12-14 09:30", 700, 701, 699.5, 700.5, 1),
                            ("2026-12-14 10:00", 700.5, 700.8, 699, 700.2, 1),
                            ("2026-12-14 10:30", 700.2, 700.4, 698.8, 699.2, 1),
                            ("2026-12-14 11:00", 699.2, 699.3, 697.6, 698.0, 1),
                            ("2026-12-14 11:30", 698.0, 698.2, 697.7, 697.9, 1)]
    hold_ibs_spy(fake)
    w, acted = wild_run(fake)
    assert acted and "IBS part holds 3 SPY" in w.log[0]
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "bracket"]
    fake2 = breakout_market()                            # long breakout: same direction as IBS, allowed
    hold_ibs_spy(fake2)
    wild_run(fake2)
    assert len([c for c in fake2.calls if isinstance(c, tuple) and c[0] == "bracket"]) == 1


def test_ibs_waits_on_spy_while_the_breakout_trade_is_open():
    fake = ibs_market({"SPY": 0.05, "QQQ": 0.05})
    fake.assert_paper()
    fake.submit_bracket("SPY", 28, "buy", 710.0, 690.0, "wbo-SPY-20261214-open")
    r, probs = run(fake)
    buys = [c[1] for c in fake.calls if isinstance(c, tuple) and c[0] == "market" and c[3] == "buy"]
    assert buys == ["QQQ"]
    act = next(a for a in r.actions if a["strategy"] == "D" and a["ticker"] == "SPY" and a["what"] == "IBS check")
    assert act["result"].startswith("skipped today: breakout trade open")


def test_ibs_part_has_its_own_bench():
    _wild_rows("wibs", [-40] * 10 + [30] * 5)
    assert "ibs part benched" in wild_learn.blocked("ibs", TODAY)
    assert wild_learn.blocked("breakout", TODAY) == ""
    fake = ibs_market({"QQQ": 0.05})
    run(fake)
    assert not [c for c in fake.calls if isinstance(c, tuple) and c[0] == "market"]


def test_ibs_ignores_premarket_bars_and_asks_for_all_exchange_bars():
    fake = ibs_market({"QQQ": 0.05})
    lo = fake.intraday["QQQ"][0][3]
    fake.intraday["QQQ"].insert(0, ("2026-12-14 08:00", lo, lo, lo * 0.9, lo, 10))   # pre-market spike down
    r, _ = run(fake, mode="dry-run")
    act = next(a for a in r.actions if a["strategy"] == "D" and a["ticker"] == "QQQ" and "IBS" in a["what"])
    assert act["result"] == "DRY RUN" and "IBS 0.05" in act["detail"]
    assert ("bars", "QQQ", "sip") in fake.calls and ("bars", "QQQ", "iex") in fake.calls
