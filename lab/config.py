"""The live paper strategies and their limits: one place for the scripts to read them.

Changing anything in STRATEGIES is a strategy rule change: C approves it in chat first.
Same rules as README.md "Paper strategies" and the Claude close-check task.
"""

START = "2026-12-04"                     # lab start: signals and scores count from here
ORDERS_SINCE = "2026-12-01T00:00:00Z"    # order history the scripts read

# Entry order: A (retired), C, C2, CW, B, D (and SPY before QQQ before IWM before DIA, XLK, XLV, XLI).
STRATEGIES = [
    # A "Small" RETIRED Dec 5, 2026 (C's decision): its $1 spreads lose once costs are counted (weekly review:
    # PF 0.84 at doubled costs) and C trades the same classic signal. Kept here so its tags stay known;
    # a retired strategy opens nothing new and still closes anything it holds.
    dict(key="A", name="Small", version="classic", tickers=["SPY", "QQQ"], bankroll=2000, width=1,
         spreads=[dict(tag="rsi2ps", kind="put_credit"), dict(tag="rsi2cs", kind="call_debit")],
         max_risk_per_spread=100, max_open_risk=300, max_open_spreads=None, retired="2026-12-05"),
    dict(key="C", name="Big", version="classic", tickers=["SPY", "QQQ", "IWM"], bankroll=5000, width=5,
         spreads=[dict(tag="bps", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=None, max_open_spreads=3),
    # C2 "Big 2" (C's decision, Dec 5): C's exact rules on 4 more ETFs so it trades about twice as often.
    # Backtest with real option prices (results/2026-12-05-c2-more-symbols.md): PF 1.88 real, 1.50 at doubled costs,
    # a weak pass picked after seeing results, so the weekly review re-checks it. One spread per ticker at most.
    dict(key="C2", name="Big 2", version="classic", start="2026-12-07", tickers=["DIA", "XLK", "XLV", "XLI"],
         bankroll=5000, width=5, spreads=[dict(tag="c2ps", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=None, max_open_spreads=4,
         take_profit=0.5),   # Dec 6 (C): close once the spread can be bought back for half the credit (#2: PF 1.88 -> 2.33)
    # CW "Big Wide" (C's decision, Dec 6): C's exact signals with $10-wide put spreads (same 0.30-delta short, long
    # $10 lower). Research night (results/2026-12-05-research-night.md): cautious PF 2.85 real / 2.53 doubled /
    # 1.94 paper vs C's 2.39 / 1.93 / 1.16; ~2x profit and ~2x risk per trade (~$835). $10,000 virtual keeps the
    # share of the bankroll at risk about the same as C's.
    dict(key="CW", name="Big Wide", version="classic", start="2026-12-07", tickers=["SPY", "QQQ", "IWM"],
         bankroll=10000, width=10, spreads=[dict(tag="cwps", kind="put_credit")],
         max_risk_per_spread=950, max_open_risk=None, max_open_spreads=3),
    dict(key="B", name="Loose", version="loose", tickers=["SPY", "QQQ"], bankroll=5000, width=5,
         spreads=[dict(tag="lps", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=None, max_open_spreads=3),
    # D "Wild" (experiment C asked for on Dec 4): dip part here; breakout part in lab/wild.py.
    dict(key="D", name="Wild", version="wild", start="2026-12-07",
         tickers=["SPY", "QQQ", "IWM", "DIA"], bankroll=5000, width=5,
         spreads=[dict(tag="wdip", kind="put_credit")],
         max_risk_per_spread=450, max_open_risk=2000, max_open_spreads=4),
]
TICKER_ORDER = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLV", "XLI"]

TAG_TO_STRATEGY = {sp["tag"]: s for s in STRATEGIES for sp in s["spreads"]}
TAG_KIND = {sp["tag"]: sp["kind"] for s in STRATEGIES for sp in s["spreads"]}
LAB_TAGS = set(TAG_TO_STRATEGY)          # option-spread tags: rsi2ps, rsi2cs, bps, c2ps, cwps, lps, wdip
SHARE_TAGS = {"wbo", "wibs"}             # D's intraday breakout (SPY shares) and IBS dip (shares)
OTHER_TAGS = {"orb", "test"} | SHARE_TAGS

# Strategy E "Research": Claude researches every trading evening and writes plans/E.json;
# lab/research.py places those trades and manages them with fixed exits.
RESEARCH = dict(
    key="E", name="Research", tag="res", bankroll=5000, start="2026-12-07",
    universe=["SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"],
    structures=["call_debit", "put_debit"],   # defined risk; cheap plain calls lost money in our tests
    min_dte=30, max_dte=60, target_dte=45,
    long_delta=0.60, short_delta=0.30,         # buy ~0.60 delta, sell ~0.30 delta (narrower if needed to fit risk)
    max_risk_per_trade=500, max_open=3, max_open_risk=1500,
    take_profit=0.50,                          # close at +50% of the debit paid
    stop_loss=0.50,                            # close at -50%
    exit_dte=10,                               # close with 10 days left at the latest
)
SPREAD_TAGS = LAB_TAGS | {RESEARCH["tag"]}

# Strategy D "Wild": intraday breakout part (lab/wild.py) and its self-learning limits (lab/wild_learn.py)
WILD = dict(
    key="D", bankroll=5000,
    breakout_tag="wbo", breakout_ticker="SPY",
    breakout_risk_usd=150,           # dollars lost if the stop is hit
    breakout_max_notional=20000,     # at most 4x the $5,000 bankroll in shares (day-trade margin)
    flatten_minutes=20,              # close the breakout trade this many minutes before the close
    bench_min_trades=15,             # a part with this many closed trades...
    bench_pf=0.9,                    # ...and a profit factor under this stops opening trades
    daily_loss_stop=250,             # D lost more than this today (closed P/L): no new D trades today
    floor=4000,                      # D's virtual account under this: D stops until C says go
    # IBS dip part (Dec 6, C's decision; research night #5): shares, run by the daily trader near the close.
    # IBS = (price - day's low) / (day's high - day's low). Buy when IBS < 0.2, sell at the first close-check
    # with IBS > 0.8 or after 5 trading days. Shares 2007-2026: PF 1.5-1.7 at doubled costs, ~31 trades a year a ticker.
    ibs_tag="wibs", ibs_tickers=["SPY", "QQQ", "IWM", "DIA"], ibs_start="2026-12-07",
    ibs_low=0.2, ibs_high=0.8, ibs_max_days=5,
    ibs_notional=2500,               # dollars of shares per trade (no margin)
    ibs_max_open=2,                  # at most 2 IBS positions at once ($5,000 = D's bankroll)
)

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


def strategy_of(tag):
    """Strategy dict for a tag (E included), or None."""
    if tag in TAG_TO_STRATEGY:
        return TAG_TO_STRATEGY[tag]
    if tag == RESEARCH["tag"]:
        return RESEARCH
    return None


def account_label(s):
    return f"alpaca-paper ({s['key']} {s['name']} ${s['bankroll']:,} virtual)"
