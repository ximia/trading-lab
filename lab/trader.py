"""Daily close check for the RSI-2 paper strategies A, B and C (runs on GitHub Actions, no AI).

Same rules as the Claude close-check task (see lab/config.py and README.md):
  1. Paper account check (refuses to run on anything else), market clock, time window.
  2. Signals for every ticker in lab/config.py TICKER_ORDER from Alpaca daily bars + the LIVE price right now (lab.rsi2).
  3. Exits first: close a strategy's spread if its exit signal fired, the rules show no position,
     or the options expire within 2 trading days. Exact legs and quantity that strategy opened.
  4. Entries (C, C2, B, D; tickers in TICKER_ORDER): open spreads within each strategy's limits.
  5. Fills: limit at mid -> halfway to natural -> natural -> cancel. Quotes re-checked each step.
     Closing orders get up to EXIT_EXTRA_TRIES more re-quoted tries at natural before they are canceled.
     Entries skip instead of a step that would break a risk limit or turn a credit into a debit.
  6. First-hour breakout (orb-) clean-up, ledger rows, self-checks, report, phone alert.

Modes: dry-run plans everything with live quotes and places nothing.
       live places PAPER orders. Switch: trader-mode.txt in the repo root ("live" or "dry-run");
       a repo variable TRADER_MODE, if set, overrides the file.

    python -m lab.trader                    # mode from trader-mode.txt (or env TRADER_MODE)
    python -m lab.trader --mode dry-run --force    # dry run now, ignoring the time window
"""
import argparse
import json
import math
import os
import sys
import time
import traceback
from datetime import date, timedelta
from math import exp, log, sqrt

import pandas as pd

from lab import checks, config as C, ledger, notify, wild_learn
from lab.broker import Alpaca, BrokerError, NotPaperError
from lab.positions import base_id, leg_nets, legs_text, parse_occ, spread_book, tag_of
from lab.rsi2 import _ncdf, bs_call, bs_put, state_from_df

NY, PT = "America/New_York", "America/Los_Angeles"

# Closing orders (a rule says the spread must go today) do not give up after the normal fill steps: they keep
# re-quoting at natural. Dec 9 (Fed day): B's SPY close chased a fast market for 4 minutes, was canceled with
# 32 minutes left and only the Claude backup closed it. Execution only: no signal, strike, size or exit rule changes.
EXIT_EXTRA_TRIES = 4          # extra tries at the re-quoted natural price, each waiting like the natural step
EXIT_EXTRA_MIN_LEFT = 8       # no extra try with fewer minutes than this before the close


class Skip(Exception):
    pass


def round2(x):
    return math.floor(x * 100 + 0.5) / 100


# ---------------------------------------------------------------------- prices and greeks
def bid_ask(q):
    bid, ask = float(q.get("bp") or 0), float(q.get("ap") or 0)
    if ask <= 0 or bid < 0 or ask < bid:
        raise Skip(f"bad quote (bid {bid}, ask {ask})")
    return bid, ask


def spread_prices(legs, quotes):
    """Net per spread (+ debit, - credit): (mid, natural). Natural = pay the ask, sell at the bid."""
    mid = nat = 0.0
    for l in legs:
        if l["symbol"] not in quotes:
            raise Skip(f"no quote for {l['symbol']}")
        bid, ask = bid_ask(quotes[l["symbol"]])
        sign = 1 if l["side"] == "buy" else -1
        mid += sign * (bid + ask) / 2
        nat += ask if l["side"] == "buy" else -bid
    return mid, nat


def leg_clash(legs, held):
    """'' if no opening leg crosses the account's position in that contract, else why (Alpaca would reject it)."""
    for l in legs:
        q = held.get(l["symbol"], 0)
        if l["side"] == "buy" and q < 0:
            return f"the account is short {l['symbol']} (another strategy), so buying it would close that leg"
        if l["side"] == "sell" and q > 0:
            return f"the account is long {l['symbol']} (another strategy), so selling it would close that leg"
    return ""


def step_price(step, mid, nat):
    return round2({"mid": mid, "halfway": (mid + nat) / 2, "natural": nat}[step])


def implied_delta(kind, S, K, T, price, r=0.04, q=0.013):
    """Delta from an option's own price (used only when Alpaca sends no greeks)."""
    f = bs_put if kind == "put" else bs_call
    lo, hi = 0.01, 3.0
    if not (f(S, K, T, lo) <= price <= f(S, K, T, hi)):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(S, K, T, mid) < price else (lo, mid)
    vol = (lo + hi) / 2
    d1 = (log(S / K) + (r - q + vol * vol / 2) * T) / (vol * sqrt(T))
    cd = exp(-q * T) * _ncdf(d1)
    return cd if kind == "call" else cd - exp(-q * T)


# ---------------------------------------------------------------------- run context
class Run:
    def __init__(self, broker, mode, force=False, repo=".", sleep=time.sleep, now=None):
        assert mode in ("live", "dry-run")
        self.b, self.mode, self.force, self.repo = broker, mode, force, repo
        self.sleep = sleep
        self._now = now or (lambda: pd.Timestamp.now(tz="UTC"))
        self.signals, self.actions, self.problems, self.notes = {}, [], [], []
        self.status = "ok"

    @property
    def live(self):
        return self.mode == "live"

    def now(self):
        return self._now()

    def minutes_left(self):
        return (self.next_close - self.now()).total_seconds() / 60

    def problem(self, severity, what, evidence=""):
        self.problems.append({"severity": severity, "what": what, "evidence": evidence})

    def act(self, strategy, ticker, what, detail="", price="", risk="", result=""):
        self.actions.append(dict(strategy=strategy, ticker=ticker, what=what, detail=detail, price=price,
                                 risk=risk, result=result))

    # ------------------------------------------------------------------ main
    def run(self):
        self.account = self.b.assert_paper()                   # raises NotPaperError -> nothing placed
        clock = self.b.clock()
        ts = pd.Timestamp(clock["timestamp"]).tz_convert("UTC")
        self.next_close = pd.Timestamp(clock["next_close"]).tz_convert("UTC")
        self.today = ts.tz_convert(NY).date()
        mins = (self.next_close - ts).total_seconds() / 60
        self.start_minutes = mins
        in_window = clock["is_open"] and C.WINDOW_MIN <= mins <= C.WINDOW_MAX
        if not in_window and not (self.force and not self.live):
            print(f"Outside the trading window (market {'open' if clock['is_open'] else 'closed'}, "
                  f"{mins:.0f} min to next close). Nothing to do.")
            return False
        if not self.force and os.path.exists(os.path.join(self.repo, "runs", f"{self.today}-trader.md")):
            print(f"Already ran today (runs/{self.today}-trader.md exists). Nothing to do.")
            return False
        if self.force and not in_window:
            self.notes.append(f"Forced dry run outside the window ({mins:.0f} min to next close): "
                              "quotes may be stale.")
            if not clock["is_open"]:
                self.next_close = self.now() + pd.Timedelta(minutes=60)   # let the plan run
        cal = self.b.calendar(self.today, self.today + timedelta(days=40))
        self.trading_days = [pd.Timestamp(c["date"]).date() for c in cal]
        self.orders = self.b.orders(after=C.ORDERS_SINCE)
        self.attempted = {base_id(o.get("client_order_id")) for o in self.orders
                          if (o.get("submitted_at") or "")[:10] >= str(self.today - timedelta(days=1))}
        self.compute_signals()
        book = spread_book(self.orders)
        self.closed_today = set()
        self.do_exits(book)
        if self.live:
            self.orders = self.b.orders(after=C.ORDERS_SINCE)
        book = spread_book(self.orders)
        if not self.live:          # dry run: pretend the planned exits happened
            book["open"] = [s for s in book["open"] if (s["tag"], s["ticker"]) not in self.closed_today]
        self.do_entries(book)
        self.orb_cleanup()
        self.do_ibs()
        if self.live:
            self.orders = self.b.orders(after=C.ORDERS_SINCE)
        self.book = spread_book(self.orders)
        return True

    # ------------------------------------------------------------------ signals
    def compute_signals(self):
        versions, start = {}, {}
        for s in C.STRATEGIES:
            start[s["version"]] = s.get("start", C.START)
            for t in s["tickers"]:
                versions.setdefault(t, set()).add(s["version"])
        for t in C.TICKER_ORDER:
            if t not in versions:
                continue
            try:
                bars = self.b.daily_bars(t)
                price = self.b.latest_price(t)
            except BrokerError as e:
                self.problem("high", f"{t}: no price data, {t} skipped today", str(e))
                continue
            for v in sorted(versions[t]):
                self.signals[(t, v)] = state_from_df(bars, price, start[v], self.today, v, label=t)

    def trading_days_until(self, d):
        return sum(1 for x in self.trading_days if self.today < x <= d)

    # ------------------------------------------------------------------ exits
    def do_exits(self, book):
        for s in C.STRATEGIES:
            tags = [sp["tag"] for sp in s["spreads"]]
            for sp in [x for x in book["open"] if x["tag"] in tags]:
                sig = self.signals.get((sp["ticker"], s["version"]))
                reasons = []
                if sig is None:
                    self.problem("high", f"{s['key']} {sp['tag']} {sp['ticker']}: open spread but no signal data",
                                 "exit rules could not be checked")
                else:
                    if sig["exit_signal_today"]:
                        reasons.append("exit signal")
                    if not sig["rule_position_open"]:
                        reasons.append("rules show no position")
                if sp["expiration"] is not None:
                    n = self.trading_days_until(sp["expiration"])
                    if n <= C.CLOSE_IF_EXPIRES_WITHIN:
                        reasons.append(f"expires in {n} trading day{'s' if n != 1 else ''}")
                if sp["kind"] == "other":
                    self.problem("high", f"{sp['tag']} {sp['ticker']}: legs don't form a normal spread",
                                 json.dumps(sp["legs"]))
                    continue
                if not reasons and s.get("take_profit") and sp["kind"] == "put_credit" and sp["entry_net"]:
                    reasons += self.take_profit_reason(s, sp)
                if reasons:
                    self.close_spread(s, sp, ", ".join(reasons))

    def take_profit_reason(self, s, sp):
        """[reason] when the spread can be bought back (mid) for (1 - take_profit) x the credit or less."""
        legs = [{"symbol": l["symbol"], "side": "buy" if l["net"] < 0 else "sell"} for l in sp["legs"]]
        try:
            mid, _ = spread_prices(legs, self.b.option_quotes([l["symbol"] for l in legs]))
        except (Skip, BrokerError) as e:
            self.problem("low", f"{sp['tag']} {sp['ticker']}: take-profit check skipped", str(e))
            return []
        credit = -sp["entry_net"]
        if credit > 0 and mid <= (1 - s["take_profit"]) * credit:
            return [f"take profit: {mid:.2f} to close vs {credit:.2f} credit"]
        return []

    def close_spread(self, s, sp, why):
        legs = [{"symbol": l["symbol"], "side": "buy" if l["net"] < 0 else "sell",
                 "position_intent": "buy_to_close" if l["net"] < 0 else "sell_to_close"} for l in sp["legs"]]
        cid = f"{sp['tag']}-{sp['ticker']}-{self.today:%Y%m%d}-close"
        label = f"close {legs_text(sp)}"
        if cid in self.attempted:
            self.act(s["key"], sp["ticker"], label, why, result="skipped: already tried today")
            self.problem("medium", f"{cid} was already tried today; not retried", "check the run log")
            return
        self.closed_today.add((sp["tag"], sp["ticker"]))
        res = self.execute(cid, legs, int(sp["qty"]), risk_fn=None)
        self.act(s["key"], sp["ticker"], label, why, res.get("price", ""), "", res["result"])
        if res.get("order") and self.live:
            o = res["order"]
            ex = float(o.get("filled_avg_price") or 0)
            pnl = round(-(sp["entry_net"] + ex) * 100 * sp["qty"], 2) if sp["entry_net"] is not None else None
            open_o = sp.get("open_order") or {}
            fallback = self.ledger_row(s, sp["tag"], sp["ticker"], sp["kind"], open_o,
                                       (open_o.get("filled_at") or "")[:10], sp.get("risk_usd"), "")
            ledger.record_close(sp["tag"], sp["ticker"], open_o.get("client_order_id", ""), str(self.today),
                                ledger.price_text(ex), pnl, o.get("client_order_id", cid),
                                ledger.fill_text(o, closing=True), f"closed: {why}", fallback,
                                path=os.path.join(self.repo, ledger.PATH))
            self.actions[-1]["result"] += f"; P/L ${pnl:,.0f}" if pnl is not None else ""

    # ------------------------------------------------------------------ entries
    def strategy_open(self, book, s):
        tags = {sp["tag"] for sp in s["spreads"]}
        mine = [x for x in book["open"] if x["tag"] in tags]
        return mine, sum(x["risk_usd"] or 0 for x in mine)

    def do_entries(self, book):
        for s in C.STRATEGIES:
            if s.get("retired"):                      # retired: opens nothing new (exits still run)
                continue
            for t in [x for x in C.TICKER_ORDER if x in s["tickers"]]:
                sig = self.signals.get((t, s["version"]))
                if not sig or not sig["entry_signal_today"]:
                    continue
                mine, _ = self.strategy_open(book, s)
                if any(x["ticker"] == t for x in mine):
                    self.act(s["key"], t, "entry signal", "", result="skipped: already has a spread on " + t)
                    continue
                if s["key"] == C.WILD["key"]:            # D learns from its own results (lab/wild_learn.py)
                    why = wild_learn.blocked("dip", self.today, ledger.read(os.path.join(self.repo, ledger.PATH)))
                    if why:
                        self.act(s["key"], t, "entry signal", f"RSI(2) {sig['rsi2']}", result="skipped: " + why)
                        continue
                for spdef in s["spreads"]:
                    mine, open_risk = self.strategy_open(book, s)
                    added = self.open_spread(s, spdef, t, sig, len(mine), open_risk)
                    if added:
                        book["open"].append(added)

    def open_spread(self, s, spdef, ticker, sig, n_open, open_risk):
        tag, kind, W = spdef["tag"], spdef["kind"], s["width"]
        cid = f"{tag}-{ticker}-{self.today:%Y%m%d}-open"
        what = "open " + ledger.STRUCTURE[kind]
        if cid in self.attempted:
            self.act(s["key"], ticker, what, result="skipped: already tried today")
            return None
        if s["max_open_spreads"] and n_open + 1 > s["max_open_spreads"]:
            self.act(s["key"], ticker, what, result=f"skipped: {n_open} open spreads (max {s['max_open_spreads']})")
            return None
        if self.minutes_left() < C.LAST_ORDER_MIN:
            self.act(s["key"], ticker, what, result="skipped: too close to the close")
            return None
        try:
            spec = self.pick_contracts(kind, ticker, W)
        except (Skip, BrokerError) as e:
            self.act(s["key"], ticker, what, result=f"skipped: {e}")
            self.problem("medium", f"{s['key']} {ticker}: entry signal but no contracts picked", str(e))
            return None

        def risk_fn(limit):
            if kind == "put_credit":
                credit = -limit
                if credit <= 0:
                    return None, "would be a debit, not a credit"
                risk = round((W - credit) * 100 * C.QTY, 2)
            else:
                if limit <= 0:
                    return None, "debit spread priced at zero or a credit"
                risk = round(limit * 100 * C.QTY, 2)
            if risk > s["max_risk_per_spread"]:
                return None, f"risk ${risk:.0f} over the ${s['max_risk_per_spread']} limit"
            if s["max_open_risk"] and open_risk + risk > s["max_open_risk"]:
                return None, f"open risk would be ${open_risk + risk:.0f} (max ${s['max_open_risk']})"
            return risk, ""

        res = self.execute(cid, spec["legs"], C.QTY, risk_fn)
        which = "short put" if kind == "put_credit" else "long call"
        detail = f"{spec['label']}, {spec['dte']}d, {which} delta {spec['delta']:+.2f}, RSI(2) {sig['rsi2']}"
        self.act(s["key"], ticker, what, detail, res.get("price", ""), res.get("risk", ""), res["result"])
        o = res.get("order")
        if not o:
            if res.get("planned"):      # dry run: count it as open for later limit checks
                return {"tag": tag, "ticker": ticker, "risk_usd": res.get("risk_num") or 0}
            return None
        net = float(o.get("filled_avg_price") or 0)
        risk = (W + net) * 100 * C.QTY if kind == "put_credit" else net * 100 * C.QTY
        self.actions[-1]["risk"] = f"${risk:.0f}"          # actual fill, not the limit price
        if self.live:
            ledger.add_open(self.ledger_row(s, tag, ticker, kind, o, str(self.today), round(risk, 2),
                                            f"signal RSI(2) {sig['rsi2']}; {res['result']}; GitHub Actions trader"),
                            path=os.path.join(self.repo, ledger.PATH))
        return {"tag": tag, "ticker": ticker, "risk_usd": risk}

    def pick_contracts(self, kind, ticker, W):
        price = next(v for k, v in self.signals.items() if k[0] == ticker)["price_used"]
        typ = "put" if kind == "put_credit" else "call"
        lo, hi = (price * 0.85, price * 1.01) if typ == "put" else (price * 0.97, price * 1.08)
        snaps = self.b.option_snapshots(ticker, typ, expiration_gte=self.today + timedelta(days=C.MIN_DTE),
                                        expiration_lte=self.today + timedelta(days=C.MAX_DTE),
                                        strike_gte=math.floor(lo), strike_lte=math.ceil(hi))
        exps = sorted({parse_occ(sym)[1] for sym in snaps if parse_occ(sym)})
        exps = [e for e in exps if C.MIN_DTE <= (e - self.today).days <= C.MAX_DTE]
        if not exps:
            raise Skip(f"no {typ} expirations {C.MIN_DTE}-{C.MAX_DTE} days out")
        # Closest to TARGET_DTE first. A brand-new weekly can list only a few strikes (Dec 7: IWM Dec 21 had
        # 260 and 267-270, so 267/262 failed): then try the next-closest expiration instead of skipping the trade.
        # The first choice is unchanged, so C and CW still share the short put whenever the first choice works.
        # All strategies share ONE Alpaca account, which nets each contract. A leg that would buy a contract the
        # account is short (or sell one it is long) is read by Alpaca as a CLOSE and the order is rejected
        # (Dec 11: D's SPY Dec 23 690/685 needed to buy the 685 put that B is short: HTTP 422 "position intent
        # mismatch"). Such an expiration is skipped like a missing strike, so the next-closest one is tried.
        held = self.option_nets()
        misses = []
        for exp_ in sorted(exps, key=lambda e: (abs((e - self.today).days - C.TARGET_DTE), e)):
            try:
                spec = self._pick_in_expiration(snaps, exp_, typ, price, W)
            except Skip as e:
                misses.append(str(e))
                continue
            clash = leg_clash(spec["legs"], held)
            if clash:
                misses.append(f"{spec['label']}: {clash}")
                continue
            return spec
        raise Skip("; ".join(misses))

    def option_nets(self):
        """{option symbol: signed contracts} the paper account holds right now (+ long, - short)."""
        try:
            rows = self.b.positions() or []
        except BrokerError as e:
            self.problem("low", "positions not readable; legs not checked against other strategies", str(e))
            return {}
        nets = {}
        for p in rows:
            sym = p.get("symbol") or ""
            if not parse_occ(sym):
                continue
            q = abs(float(p.get("qty") or 0))
            nets[sym] = -q if (p.get("side") == "short" or float(p.get("qty") or 0) < 0) else q
        return nets

    def _pick_in_expiration(self, snaps, exp_, typ, price, W):
        dte = (exp_ - self.today).days
        chain = {}
        for sym, snap in snaps.items():
            p = parse_occ(sym)
            if p and p[1] == exp_ and p[2] == typ:
                d = (snap.get("greeks") or {}).get("delta")
                if d is None:
                    try:
                        b_, a_ = bid_ask(snap.get("latestQuote") or {})
                        d = implied_delta(typ, price, p[3], max(dte, 1) / 365, (b_ + a_) / 2)
                    except Skip:
                        d = None
                chain[p[3]] = (sym, snap, d)
        target = C.SHORT_PUT_DELTA if typ == "put" else C.LONG_CALL_DELTA
        cands = [(k, v) for k, v in chain.items() if v[2] is not None]
        if not cands:
            raise Skip(f"no deltas for {exp_}")
        k1, (sym1, _, d1) = min(cands, key=lambda kv: (abs(kv[1][2] - target), kv[0]))
        k2 = k1 - W if typ == "put" else k1 + W
        if k2 not in chain:
            raise Skip(f"no {k2:g} strike for {exp_}")
        sym2 = chain[k2][0]
        if typ == "put":          # sell the ~0.30 delta put, buy W lower
            legs = [{"symbol": sym1, "side": "sell", "position_intent": "sell_to_open"},
                    {"symbol": sym2, "side": "buy", "position_intent": "buy_to_open"}]
        else:                      # buy the ~0.50 delta call, sell W higher
            legs = [{"symbol": sym1, "side": "buy", "position_intent": "buy_to_open"},
                    {"symbol": sym2, "side": "sell", "position_intent": "sell_to_open"}]
        label = f"{exp_:%b %d} {max(k1, k2):g}/{min(k1, k2):g} {typ}s"
        return {"legs": legs, "expiration": exp_, "dte": dte, "delta": d1, "label": label}

    # ------------------------------------------------------------------ fills
    def execute(self, cid, legs, qty, risk_fn):
        """Work one multi-leg order through the fill steps. Returns a result dict."""
        syms = [l["symbol"] for l in legs]
        if not self.live:
            try:
                mid, nat = spread_prices(legs, self.b.option_quotes(syms))
            except (Skip, BrokerError) as e:
                return {"result": f"dry run: no usable quotes ({e})"}
            plan, risk_num, stop = [], None, ""
            for step, _ in C.FILL_STEPS:
                lim = step_price(step, mid, nat)
                if risk_fn:
                    r, why = risk_fn(lim)
                    if r is None:
                        stop = f"{step} {lim:+.2f}: {why}"
                        break
                    risk_num = r
                plan.append(f"{step} {lim:+.2f}")
            if not plan:
                return {"result": f"DRY RUN: would skip ({stop})"}
            return {"result": "DRY RUN: would place" + (f"; would stop before {stop}" if stop else ""),
                    "price": " > ".join(plan), "planned": True,
                    "risk": f"${risk_num:.0f}" if risk_num is not None else "", "risk_num": risk_num}

        order, last_lim, risk_num = None, None, None
        steps = list(C.FILL_STEPS)
        if risk_fn is None:                                  # closing order: keep trying at natural
            steps += [("natural", C.FILL_STEPS[-1][1])] * EXIT_EXTRA_TRIES
        for i, (step, wait) in enumerate(steps):
            if self.minutes_left() < (C.LAST_ORDER_MIN if order is None else 1):
                break
            if i >= len(C.FILL_STEPS) and self.minutes_left() < EXIT_EXTRA_MIN_LEFT:
                break
            try:
                mid, nat = spread_prices(legs, self.b.option_quotes(syms))
            except (Skip, BrokerError) as e:
                if order is None:
                    return {"result": f"skipped: no usable quotes ({e})"}
                break
            lim = step_price(step, mid, nat)
            if risk_fn is None and abs(lim) < 0.01:
                lim = 0.01                                  # closing a near-worthless spread
            if risk_fn:
                r, why = risk_fn(lim)
                if r is None:
                    if order is not None:
                        done = self.cancel_and_check(order)
                        if done:
                            return self.filled(done, step, risk_num)
                    return {"result": f"skipped at {step}: {why}", "price": f"{lim:+.2f}"}
                risk_num = r
            try:
                if order is None:
                    order = self.b.submit_mleg(cid, legs, lim, qty)
                elif i >= len(C.FILL_STEPS) and lim == last_lim:
                    pass                                     # extra try, natural unchanged: keep the order working
                else:
                    order = self.b.replace(order["id"], lim, f"{cid}-r{i}")
            except BrokerError as e:
                found = self.b.order_by_client_id(cid if order is None else f"{cid}-r{i}")
                if found:
                    order = found
                elif order is None:
                    self.problem("high", f"{cid}: order rejected", str(e))
                    return {"result": f"ERROR: order rejected ({str(e)[:120]})"}
                else:
                    cur = self.b.get_order(order["id"])
                    if cur.get("status") == "filled":
                        return self.filled(cur, step, risk_num)
                    self.problem("high", f"{cid}: re-price failed", str(e))
                    break
            last_lim = lim
            done = self.wait_fill(order, wait)
            if done is not None:
                if done.get("status") == "filled":
                    return self.filled(done, step, risk_num)
                self.problem("high", f"{cid}: order ended as {done.get('status')}", "")
                return {"result": f"ERROR: order {done.get('status')}", "price": f"{lim:+.2f}"}
        if order is None:
            return {"result": "skipped: too close to the close"}
        done = self.cancel_and_check(order)
        if done:
            return self.filled(done, "natural", risk_num)
        self.problem("medium", f"{cid}: no fill after all price steps; canceled",
                     f"last limit {last_lim:+.2f}" if last_lim is not None else "")
        return {"result": "unfilled: canceled", "price": f"{last_lim:+.2f}" if last_lim is not None else ""}

    def filled(self, o, step, risk_num):
        p = float(o.get("filled_avg_price") or 0)
        return {"order": o, "result": f"filled at {step}", "price": ledger.price_text(p),
                "risk": f"${risk_num:.0f}" if risk_num is not None else ""}

    def wait_fill(self, order, seconds):
        """Poll until filled or finished; None if still working after `seconds`."""
        waited = 0
        while True:
            o = self.b.get_order(order["id"])
            st = o.get("status")
            if st == "filled" or st in ("canceled", "expired", "rejected", "done_for_day"):
                return o
            if waited >= seconds:
                return None
            self.sleep(C.POLL_SECONDS)
            waited += C.POLL_SECONDS

    def cancel_and_check(self, order):
        """Cancel; return the order if it filled in the meantime, else None."""
        try:
            self.b.cancel(order["id"])
        except BrokerError:
            pass
        for _ in range(6):
            o = self.b.get_order(order["id"])
            if o.get("status") == "filled":
                return o
            if o.get("status") in ("canceled", "expired", "rejected"):
                return None
            self.sleep(2)
        self.problem("high", f"{order.get('client_order_id')}: cancel not confirmed", o.get("status", "?"))
        return None

    # ------------------------------------------------------------------ orb clean-up
    def orb_cleanup(self):
        for o in self.orders:
            if tag_of(o.get("client_order_id")) == "orb" and o.get("status") in (
                    "new", "accepted", "partially_filled", "held", "pending_new"):
                if self.live:
                    try:
                        self.b.cancel(o["id"])
                    except BrokerError as e:
                        self.problem("high", f"could not cancel {o['client_order_id']}", str(e))
                self.act("orb", o.get("symbol", ""), "cancel open orb order", result="done" if self.live else "DRY RUN")
        for sym, q in leg_nets(self.orders, tags={"orb"}).items():
            if parse_occ(sym):
                continue
            side = "sell" if q > 0 else "buy"
            if self.live:
                try:
                    self.b.submit_market(sym, abs(q), side, f"orb-{sym}-{self.today:%Y%m%d}-eod")
                except BrokerError as e:
                    self.problem("high", f"could not close orb position {sym}", str(e))
            self.act("orb", sym, f"{side} {abs(q):g} shares (orb clean-up)", result="sent" if self.live else "DRY RUN")

    # ------------------------------------------------------------------ D: IBS dip (shares)
    def ibs_now(self, t):
        """(IBS, price, high, low) right now: today's regular-session range so far plus the latest trade.
        Range: all-exchange (SIP) 5-minute bars up to 16 minutes ago (free plan limit) + IEX bars for the rest.
        Pre-market bars are left out (the research used regular-hours highs and lows)."""
        price = self.b.latest_price(t)
        open_ = pd.Timestamp(f"{self.today} 09:30", tz=NY)
        frames = [self.b.intraday_bars(t, self.today, "5Min")]
        try:
            frames.append(self.b.intraday_bars(t, self.today, "5Min", feed="sip",
                                               end=self.now() - pd.Timedelta(minutes=16)))
        except BrokerError as e:
            self.problem("low", f"D IBS {t}: all-exchange bars not available, IEX bars only", str(e)[:200])
        highs, lows = [price], [price]
        for b in frames:
            b = b[b.ts >= open_] if len(b) else b
            if len(b):
                highs.append(float(b.high.max()))
                lows.append(float(b.low.min()))
        hi, lo = max(highs), min(lows)
        if hi - lo <= 0:
            raise Skip("no range today yet")
        return (price - lo) / (hi - lo), price, hi, lo

    def do_ibs(self):
        W = C.WILD
        tag = W["ibs_tag"]
        mine = [o for o in self.orders if tag_of(o.get("client_order_id")) == tag]
        held = {t: q for t, q in leg_nets(mine).items() if q}
        started = self.today >= date.fromisoformat(W["ibs_start"])
        if not started and not held:
            return
        seen = []
        busy = self.breakout_busy()
        for t in W["ibs_tickers"]:
            if t in busy:
                # Alpaca rejects an order while an opposite-side order on the same stock is open, so IBS waits
                self.act("D", t, "IBS check", result=f"skipped today: {busy[t]}")
                continue
            try:
                ibs, price, hi, lo = self.ibs_now(t)
            except Skip as e:
                self.problem("low", f"D IBS {t}: no IBS today", str(e))
                continue
            except BrokerError as e:
                self.problem("medium", f"D IBS {t}: could not read today's range", str(e))
                continue
            seen.append(f"{t} {ibs:.2f}")
            q = held.get(t, 0)
            if q:
                entry = [o for o in mine if o.get("symbol") == t and base_id(o["client_order_id"]).endswith("-open")
                         and float(o.get("filled_qty") or 0) > 0][-1:]
                e_day = pd.Timestamp(entry[0]["filled_at"]).tz_convert(NY).date() if entry else self.today
                days = sum(1 for c in self.b.calendar(e_day, self.today)
                           if e_day < pd.Timestamp(c["date"]).date() <= self.today)
                why = (f"IBS {ibs:.2f} > {W['ibs_high']}" if ibs > W["ibs_high"]
                       else f"held {days} trading days" if days >= W["ibs_max_days"] else "")
                if why and self.ibs_trade(t, q, "sell", price, why, entry[0] if entry else None):
                    held.pop(t)                    # a sold position no longer counts toward the 2-open cap
                continue
            if not started or ibs >= W["ibs_low"]:
                continue
            if len(held) >= W["ibs_max_open"]:
                self.act("D", t, f"IBS dip {ibs:.2f}", result=f"skipped: {len(held)} IBS positions already open")
                continue
            why = wild_learn.blocked("ibs", self.today, ledger.read(os.path.join(self.repo, ledger.PATH)))
            if why:                                # D's daily loss stop / floor, or the IBS part benched
                self.act("D", t, f"IBS dip {ibs:.2f}", result="skipped: " + why)
                continue
            qty = int(W["ibs_notional"] // price)
            if qty < 1:
                continue
            if self.ibs_trade(t, qty, "buy", price, f"IBS {ibs:.2f} < {W['ibs_low']} (range {lo:.2f}-{hi:.2f})"):
                held[t] = qty
        if seen:
            self.notes.append("D IBS now: " + ", ".join(seen))

    def breakout_busy(self):
        """{ticker: reason} while D's breakout part holds shares or has working orders there."""
        W = C.WILD
        bo = [o for o in self.orders if tag_of(o.get("client_order_id")) == W["breakout_tag"]]
        out = {}
        net = leg_nets(bo).get(W["breakout_ticker"], 0)
        working = [x for o in bo for x in [o] + list(o.get("legs") or [])
                   if x.get("status") in ("new", "accepted", "partially_filled", "held", "pending_new",
                                          "pending_replace", "accepted_for_bidding")]
        if net or working:
            out[W["breakout_ticker"]] = (f"breakout trade open ({net:+g} shares)" if net
                                         else "breakout orders still working")
        return out

    def ibs_trade(self, t, qty, side, price, why, entry=None):
        W = C.WILD
        tag, opening = W["ibs_tag"], side == "buy"
        cid = f"{tag}-{t}-{self.today:%Y%m%d}-{'open' if opening else 'close'}"
        label = f"{'buy' if opening else 'sell'} {qty:g} {t} shares (IBS)"
        if cid in self.attempted:
            self.act("D", t, label, why, result="skipped: already tried today")
            return False
        if not self.live:
            self.act("D", t, label, why, f"~{price:.2f}", f"${qty * price:,.0f}" if opening else "", "DRY RUN")
            return True
        try:
            o = self.b.submit_market(t, qty, side, cid)
            for _ in range(12):
                if o.get("status") == "filled":
                    break
                self.sleep(5)
                o = self.b.get_order(o["id"])
        except BrokerError as e:
            self.problem("high", f"D IBS {t}: {side} order failed", str(e))
            self.act("D", t, label, why, result="ERROR")
            return False
        if o.get("status") != "filled":
            self.problem("high", f"D IBS {t}: {side} order not filled after 60s", f"status {o.get('status')}")
            self.act("D", t, label, why, result=f"not filled ({o.get('status')})")
            return False
        fill = float(o["filled_avg_price"])
        path = os.path.join(self.repo, ledger.PATH)
        acct = "alpaca-paper (D Wild $5,000 virtual)"
        if opening:
            ledger.add_open({"opened": str(self.today), "closed": "", "strategy_tag": tag, "ticker": t,
                             "structure": "shares (IBS dip)", "legs": f"buy {qty} {t} @ {fill:.2f}", "qty": str(qty),
                             "entry_price": f"{fill:.2f}", "exit_price": "", "max_risk_usd": f"{qty * fill:.0f}",
                             "pnl_usd": "", "account": acct, "order_ids": cid, "notes": why}, path=path)
            self.act("D", t, label, why, f"{fill:.2f}", f"${qty * fill:,.0f}", "filled")
        else:
            en = float(entry["filled_avg_price"]) if entry else None
            pnl = round((fill - en) * qty, 2) if en else None
            fallback = {"opened": (entry or {}).get("filled_at", "")[:10], "strategy_tag": tag, "ticker": t,
                        "qty": f"{qty:g}", "entry_price": f"{en:.2f}" if en else "", "account": acct,
                        "order_ids": (entry or {}).get("client_order_id", ""), "structure": "shares (IBS dip)"}
            ledger.record_close(tag, t, (entry or {}).get("client_order_id", ""), str(self.today), f"{fill:.2f}", pnl,
                                cid, f"sell {qty:g} {t} @ {fill:.2f}", f"closed: {why}", fallback, path=path)
            self.act("D", t, label, why, f"{fill:.2f}", "", "filled" + (f"; P/L ${pnl:,.2f}" if pnl is not None else ""))
        return True

    # ------------------------------------------------------------------ ledger row
    def ledger_row(self, s, tag, ticker, kind, o, opened, risk, notes):
        net = float(o.get("filled_avg_price") or 0) if o else 0
        sp_label = legs_text({"legs": [{"symbol": l["symbol"], "net": 1} for l in (o.get("legs") or [])]}) \
            if o and o.get("legs") else ""
        return {"opened": opened, "closed": "", "strategy_tag": tag, "ticker": ticker,
                "structure": ledger.STRUCTURE.get(kind, kind), "legs": f"{sp_label}: {ledger.fill_text(o)}" if o else "",
                "qty": str(C.QTY), "entry_price": ledger.price_text(net) if o else "", "exit_price": "",
                "max_risk_usd": f"{risk:.0f}" if risk is not None else "", "pnl_usd": "",
                "account": C.account_label(s), "order_ids": (o or {}).get("client_order_id", ""), "notes": notes}


# ---------------------------------------------------------------------- report
def virtual_accounts(book):
    rows = []
    for s in C.STRATEGIES:
        tags = {sp["tag"] for sp in s["spreads"]}
        closed = [x for x in book["closed"] if x["tag"] in tags]
        opn = [x for x in book["open"] if x["tag"] in tags]
        pnl = sum(x["pnl_usd"] for x in closed)
        # D's share parts (breakout wbo, IBS wibs) are not in the spread book: its full account is in
        # runs/wild_scoreboard.md, so say so instead of showing a spreads-only figure as D's whole account
        label = f"{s['key']} {s['name']}" + (" (spreads only)" if s["key"] == "D" else "")
        rows.append({"strategy": label, "bankroll": s["bankroll"], "closed_trades": len(closed),
                     "closed_pnl": round(pnl, 2), "value": round(s["bankroll"] + pnl, 2),
                     "open_spreads": len(opn), "open_risk": round(sum(x["risk_usd"] or 0 for x in opn), 2)})
    R = C.RESEARCH
    closed = [x for x in book["closed"] if x["tag"] == R["tag"]]
    opn = [x for x in book["open"] if x["tag"] == R["tag"]]
    pnl = sum(x["pnl_usd"] for x in closed)
    rows.append({"strategy": f"{R['key']} {R['name']}", "bankroll": R["bankroll"], "closed_trades": len(closed),
                 "closed_pnl": round(pnl, 2), "value": round(R["bankroll"] + pnl, 2), "open_spreads": len(opn),
                 "open_risk": round(sum(x["risk_usd"] or 0 for x in opn), 2)})
    return rows


def write_report(run, problems, repo="."):
    now_pt = run.now().tz_convert(PT)
    mode = "LIVE (paper)" if run.live else "DRY RUN"
    md = [f"# Trader run {run.today} {now_pt:%H:%M} PT ({mode})", ""]
    md += [f"Paper account confirmed. Minutes to the close at start: {run.start_minutes:.0f}."] + \
          [f"- {n}" for n in run.notes] + [""]
    md += ["## Signals (live price)", "",
           "| Ticker | Price | RSI(2) | 5-day avg | 200-day avg | Classic (C, C2, CW) | Loose (B) | Wild (D) |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for t in C.TICKER_ORDER:
        c, l, w = (run.signals.get((t, v)) for v in ("classic", "loose", "wild"))
        base = c or l or w
        if not base:
            md.append(f"| {t} | n/a | | | | | | |")
            continue

        def word(sg):
            if not sg:
                return "-"
            return "ENTRY" if sg["entry_signal_today"] else "EXIT" if sg["exit_signal_today"] else \
                "in trade" if sg["rule_position_open"] else "no"
        md.append(f"| {t} | {base['price_used']:.2f} | {base['rsi2']} | {base['sma5']} | {base['sma200']} | "
                  f"{word(c)} | {word(l)} | {word(w)} |")
    md += ["", "## Actions", ""]
    if run.actions:
        md += ["| Strat | Ticker | What | Detail | Price | Max risk | Result |", "| --- | --- | --- | --- | --- | --- | --- |"]
        md += [f"| {a['strategy']} | {a['ticker']} | {a['what']} | {a['detail']} | {a['price']} | {a['risk']} | "
               f"{a['result']} |" for a in run.actions]
    else:
        md.append("No signals, nothing to do.")
    md += ["", "## Virtual accounts", "", "| Strategy | Bankroll | Closed trades | Closed P/L | Value | Open | Open risk |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in virtual_accounts(run.book):
        md.append(f"| {r['strategy']} | ${r['bankroll']:,} | {r['closed_trades']} | ${r['closed_pnl']:,.2f} | "
                  f"${r['value']:,.2f} | {r['open_spreads']} | ${r['open_risk']:,.0f} |")
    md += ["", "D Wild's share trades (breakout, IBS) are scored in runs/wild_scoreboard.md.",
           "", "## Self-checks", ""]
    md += [f"- **{p['severity']}**: {p['what']}" + (f" ({p['evidence']})" if p["evidence"] else "")
           for p in problems] or ["All checks passed."]
    text = "\n".join(md) + "\n"
    os.makedirs(os.path.join(repo, "runs"), exist_ok=True)
    # a forced (manual) dry run gets its own file so it never blocks the day's scheduled run
    name = f"{run.today}-trader{'-manual' if run.force else ''}.md"
    with open(os.path.join(repo, "runs", name), "w") as f:
        f.write(text)
    if run.force:
        notify.summary(text)
        return text
    with open(os.path.join(repo, "runs", "last_trader.json"), "w") as f:
        json.dump({"date": str(run.today), "time_pt": f"{now_pt:%H:%M}", "mode": run.mode,
                   "actions": len(run.actions), "problems": len(problems),
                   "worst": max((p["severity"] for p in problems), key=checks.SEV_RANK.get, default="none")},
                  f, indent=1)
    notify.summary(text)
    return text


def phone_message(run, problems):
    lines = []
    for a in run.actions:
        lines.append(f"{a['strategy']} {a['ticker']}: {a['what']} {a['detail']}".strip())
        lines.append(f"  {a['price']} {('risk ' + a['risk']) if a['risk'] else ''} -> {a['result']}".rstrip())
    for p in problems:
        if p["severity"] in ("high", "medium"):
            lines.append(f"[{p['severity']}] {p['what']}")
    rsi = [f"{t} {next(v for k, v in run.signals.items() if k[0] == t)['rsi2']:.0f}" for t in C.TICKER_ORDER
           if any(k[0] == t for k in run.signals)]
    if rsi:
        lines.append("RSI(2): " + ", ".join(rsi))
    lines.append("Paper trades only." if run.live else "Dry run: nothing was placed.")
    return "\n".join(lines)


MODE_FILE = "trader-mode.txt"


def default_mode(repo="."):
    """The repo variable TRADER_MODE wins if set; otherwise the first word of trader-mode.txt.
    Anything other than "live" means dry run."""
    word = os.environ.get("TRADER_MODE", "").strip().lower()
    if not word:
        try:
            with open(os.path.join(repo, MODE_FILE)) as f:
                lines = [l.split("#")[0].strip().lower() for l in f]
            word = next((l for l in lines if l), "")
        except OSError:
            word = ""
    return "live" if word == "live" else "dry-run"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["live", "dry-run"], default=default_mode())
    ap.add_argument("--force", action="store_true", help="dry run now even outside the time window")
    a = ap.parse_args(argv)
    if a.force and a.mode == "live":
        print("--force only works with --mode dry-run.")
        return 2
    try:
        b = Alpaca()
        run = Run(b, a.mode, force=a.force)
        if not run.run():
            return 0
    except NotPaperError as e:
        notify.push("Lab trader STOPPED: not a paper account", str(e), priority="urgent", tags=["rotating_light"])
        checks.write_alerts([{"severity": "high", "what": "Trader refused to run: not a paper account",
                              "evidence": str(e)}], source="trader")
        print(e)
        return 1
    except Exception as e:                                       # crash: alert, place nothing more
        tb = traceback.format_exc()
        print(tb)
        notify.push("Lab trader CRASHED", f"{type(e).__name__}: {str(e)[:300]}", priority="high", tags=["warning"])
        checks.write_alerts([{"severity": "high", "what": f"Trader crashed: {type(e).__name__}",
                              "evidence": str(e)[:300]}], source="trader")
        return 1
    problems = run.problems + checks.run_checks(b, run.orders, run.signals, run.today, run.trading_days,
                                                run.mode, actions=run.actions)
    write_report(run, problems)
    wild_learn.write_scoreboard(run.today)
    checks.write_alerts(problems, source=f"trader {run.mode}")
    if run.actions or any(p["severity"] in ("high", "medium") for p in problems):
        n = len(run.actions)
        title = f"Lab trader{' (DRY RUN)' if not run.live else ''}: {n} action{'s' if n != 1 else ''}"
        if any(p["severity"] == "high" for p in problems):
            title += ", PROBLEM"
        notify.push(title, phone_message(run, problems),
                    priority="high" if any(p["severity"] == "high" for p in problems) else "default")
    return 0


if __name__ == "__main__":
    sys.exit(main())
