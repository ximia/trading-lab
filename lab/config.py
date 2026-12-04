"""The live paper strategies and their limits: one place for the scripts to read them.

Changing anything in STRATEGIES is a strategy rule change: C approves it in chat first.
Same rules as README.md "Paper strategies" and the Claude close-check task.
"""

START = "2026-12-04"                     # lab start: signals and scores count from here
ORDERS_SINCE = "2026-12-01T00:00:00Z"    # order history the scripts read

# Entry order: A, then C, then B (and SPY before QQQ before IWM).
STRATEGIES = [
    dict(key="A", name="Small", version="classic", tickers=["SPY", "QQQ"], bankroll=2000, width=1,
         spreads=[dict(tag="rsi2ps", kind="put_credit"), dict(tag="rsi2cs", kind="call_debit")],
         max_risk_per_spread=100, max_open_risk=300, max_open_spreads=None),
    dict(key="C", name="Big", version="classic", tickers=["SPY", "QQQ", "IWM"], bankroll=5000, width=5,
         spreads=[dict(tag="bps", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=None, max_open_spreads=3),
    dict(key="B", name="Loose", version="loose", tickers=["SPY", "QQQ"], bankroll=5000, width=5,
         spreads=[dict(tag="lps", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=None, max_open_spreads=3),
]
TICKER_ORDER = ["SPY", "QQQ", "IWM"]

TAG_TO_STRATEGY = {sp["tag"]: s for s in STRATEGIES for sp in s["spreads"]}
TAG_KIND = {sp["tag"]: sp["kind"] for s in STRATEGIES for sp in s["spreads"]}
LAB_TAGS = set(TAG_TO_STRATEGY)          # rsi2ps, rsi2cs, bps, lps
OTHER_TAGS = {"orb", "test"}

# Contract choice
TARGET_DTE, MIN_DTE, MAX_DTE = 14, 10, 18
SHORT_PUT_DELTA = -0.30                  # put credit spread: sell this delta, buy W dollars lower
LONG_CALL_DELTA = 0.50                   # call debit spread: buy this delta, sell W dollars higher
QTY = 1

# Exits
CLOSE_IF_EXPIRES_WITHIN = 2              # trading days

# Fills (Dec 4 test: Alpaca paper fills near the natural price, not at mid)
FILL_STEPS = [("mid", 120), ("halfway", 60), ("natural", 60)]   # (price, seconds to wait)
POLL_SECONDS = 10

# When the trader acts (minutes before the close, from the Alpaca clock)
WINDOW_MIN, WINDOW_MAX = 10, 40
LAST_ORDER_MIN = 4                       # start no new order with fewer minutes than this left


def account_label(s):
    return f"alpaca-paper ({s['key']} {s['name']} ${s['bankroll']:,} virtual)"
