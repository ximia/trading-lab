"""A small simulated Alpaca paper account for offline tests (no network, no keys).

- Option chains priced with Black-Scholes; quotes = price +/- half_spread.
- Multi-leg limit orders fill only once the limit reaches the natural price minus `fill_edge`
  (Dec 4 lesson: paper fills near the natural price, not at mid).
- Positions are what the filled orders add up to (plus any `extra_positions`).
"""
import uuid
from datetime import date, timedelta

import pandas as pd

from lab.broker import NotPaperError, BrokerError, bars_to_frame
from lab.positions import leg_nets, parse_occ
from lab.rsi2 import bs_call, bs_put

NY = "America/New_York"


def business_days(end, n):
    days, d = [], end
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return sorted(days)


def trend_closes(n, start=500.0, drift=0.001):
    return [start * (1 + drift) ** i for i in range(n)]


class FakeAlpaca:
    def __init__(self, today=date(2026, 12, 14), minutes_to_close=30, paper=True, closes=None,
                 live_prices=None, vol=0.18, half_spread=0.03, fill_edge=0.0):
        self.today = today
        self.t0 = pd.Timestamp(f"{today} 21:00", tz="UTC") - pd.Timedelta(minutes=minutes_to_close)
        self.close_ts = pd.Timestamp(f"{today} 21:00", tz="UTC")
        self.elapsed = 0.0
        self.paper = paper
        self.vol, self.half_spread, self.fill_edge = vol, half_spread, fill_edge
        self.closes = closes or {}
        self.live_prices = live_prices or {}
        self.orders_ = []
        self.extra_positions = {}
        self.intraday = {}
        self.ex_dividend_today = {}                      # {symbol: dollars}
        self.calls = []
        self.paper_checked = False

    # time
    def now(self):
        return self.t0 + pd.Timedelta(seconds=self.elapsed)

    def sleep(self, s):
        self.elapsed += s

    # account
    def assert_paper(self):
        self.calls.append("assert_paper")
        if not self.paper:
            raise NotPaperError("Account number does not look like a paper account")
        self.paper_checked = True
        return {"account_number": "PA0000TEST", "status": "ACTIVE"}

    def clock(self):
        return {"timestamp": self.now().isoformat(), "is_open": self.now() < self.close_ts,
                "next_close": self.close_ts.isoformat(), "next_open": None}

    def calendar(self, start, end):
        d, out = pd.Timestamp(start).date(), []
        while d <= pd.Timestamp(end).date():
            if d.weekday() < 5:
                out.append({"date": str(d)})
            d += timedelta(days=1)
        return out

    # data
    def daily_bars(self, symbol, days=600, adjustment="all"):
        closes = self.closes[symbol]
        if adjustment == "all" and symbol in self.ex_dividend_today:      # history lowered, like Alpaca
            f = 1 - self.ex_dividend_today[symbol] / closes[-1]
            closes = [c * f for c in closes]
        days_ = business_days(self.today - timedelta(days=1), len(closes))
        rows = [{"t": f"{d}T05:00:00Z", "o": c, "h": c, "l": c, "c": c, "v": 1000} for d, c in zip(days_, closes)]
        return bars_to_frame(rows, symbol)

    def latest_price(self, symbol):
        return self.live_prices.get(symbol, self.closes[symbol][-1])

    def _theo(self, sym):
        root, exp, typ, k = parse_occ(sym)
        S = self.latest_price(root)
        T = max((exp - self.today).days, 1) / 365
        return (bs_put if typ == "put" else bs_call)(S, k, T, self.vol), S, T, typ, k

    def _quote(self, sym):
        p = self._theo(sym)[0]
        return {"bp": round(max(p - self.half_spread, 0.0), 2), "ap": round(max(p + self.half_spread, 0.01), 2)}

    def _delta(self, sym):
        from math import exp, log, sqrt
        from lab.rsi2 import _ncdf
        _, S, T, typ, k = self._theo(sym)
        r, q, v = 0.04, 0.013, self.vol
        d1 = (log(S / k) + (r - q + v * v / 2) * T) / (v * sqrt(T))
        cd = exp(-q * T) * _ncdf(d1)
        return cd if typ == "call" else cd - exp(-q * T)

    def option_snapshots(self, underlying, kind, expiration_gte=None, expiration_lte=None, expiration=None,
                         strike_gte=None, strike_lte=None):
        out = {}
        d = self.today
        while d <= self.today + timedelta(days=70):
            if d.weekday() in (2, 4):                         # Wednesdays and Fridays
                ok = (expiration_gte is None or d >= expiration_gte) and \
                     (expiration_lte is None or d <= expiration_lte) and (expiration is None or d == expiration)
                if ok:
                    for k in range(int(strike_gte), int(strike_lte) + 1):
                        if (underlying, d, k) in getattr(self, "missing_strikes", ()):
                            continue                          # sparse new weekly (IWM Dec 21, 2026)
                        sym = f"{underlying}{d:%y%m%d}{'P' if kind == 'put' else 'C'}{k * 1000:08d}"
                        out[sym] = {"latestQuote": self._quote(sym), "greeks": {"delta": round(self._delta(sym), 4)}}
            d += timedelta(days=1)
        self.calls.append(("option_snapshots", underlying, kind))
        return out

    def option_quotes(self, symbols):
        return {s: self._quote(s) for s in symbols}

    # orders
    def _natural(self, legs):
        nat = 0.0
        for l in legs:
            q = self._quote(l["symbol"])
            nat += q["ap"] if l["side"] == "buy" else -q["bp"]
        return round(nat, 2)

    def _new(self, cid, legs, limit, qty, replaces=None):
        if any(o["client_order_id"] == cid for o in self.orders_):
            raise BrokerError("HTTP 422 client_order_id must be unique")
        o = {"id": str(uuid.uuid4()), "client_order_id": cid, "status": "new", "order_class": "mleg",
             "qty": str(qty), "filled_qty": "0", "filled_avg_price": None, "limit_price": f"{limit:.2f}",
             "submitted_at": self.now().isoformat(), "filled_at": None, "replaces": replaces,
             "legs": [{"symbol": l["symbol"], "side": l["side"], "position_intent": l["position_intent"],
                       "filled_qty": "0", "filled_avg_price": None} for l in legs]}
        self.orders_.append(o)
        return o

    def submit_mleg(self, client_order_id, legs, limit_price, qty=1):
        assert self.paper_checked, "order before paper check"
        self.calls.append(("submit", client_order_id, round(limit_price, 2)))
        # Like Alpaca: one net position per contract, so an "open" leg against the opposite position is rejected
        # (Dec 11: HTTP 422 position intent mismatch, inferred: buy_to_close, specified: buy_to_open).
        nets = {p["symbol"]: float(p["qty"]) * (-1 if p["side"] == "short" else 1) for p in self.positions()}
        for l in legs:
            q = nets.get(l["symbol"], 0)
            if l["position_intent"].endswith("_to_open") and ((l["side"] == "buy" and q < 0) or
                                                              (l["side"] == "sell" and q > 0)):
                raise BrokerError(f"POST /v2/orders: HTTP 422 position intent mismatch, inferred: "
                                  f"{l['side']}_to_close, specified: {l['position_intent']}")
        return dict(self._new(client_order_id, legs, limit_price, qty))

    def replace(self, order_id, limit_price, client_order_id):
        o = self._get(order_id)
        if o["status"] != "new":
            raise BrokerError("HTTP 422 order is not replaceable")
        self.calls.append(("replace", client_order_id, round(limit_price, 2)))
        o["status"] = "replaced"
        legs = [{"symbol": l["symbol"], "side": l["side"], "position_intent": l["position_intent"]} for l in o["legs"]]
        return dict(self._new(client_order_id, legs, limit_price, int(o["qty"]), replaces=order_id))

    def cancel(self, order_id):
        o = self._get(order_id)
        self.calls.append(("cancel", o["client_order_id"]))
        if o["status"] == "new":
            o["status"] = "canceled"

    def _get(self, order_id):
        for o in self.orders_:
            if o["id"] == order_id:
                return o
            for l in o.get("legs") or []:
                if l.get("id") == order_id:
                    return l
        raise BrokerError("HTTP 404 order not found")

    def _try_fill(self, o):
        if o["status"] != "new" or o.get("order_class") != "mleg":
            return
        legs = o["legs"]
        nat = self._natural(legs)
        lim = float(o["limit_price"])
        if lim >= nat - self.fill_edge - 1e-9:
            # fill at the limit: sell legs at the bid, the first buy leg absorbs the difference
            prices = {}
            for l in legs:
                q = self._quote(l["symbol"])
                prices[l["symbol"]] = q["bp"] if l["side"] == "sell" else q["ap"]
            diff = nat - lim
            first_buy = next((l for l in legs if l["side"] == "buy"), None)
            if first_buy:
                prices[first_buy["symbol"]] = round(prices[first_buy["symbol"]] - diff, 2)
            for l in legs:
                l["filled_qty"] = o["qty"]
                l["filled_avg_price"] = f"{prices[l['symbol']]:.2f}"
            o["status"] = "filled"
            o["filled_qty"] = o["qty"]
            o["filled_avg_price"] = f"{lim:.2f}"
            o["filled_at"] = self.now().isoformat()

    def get_order(self, order_id):
        o = self._get(order_id)
        self._try_fill(o)
        return dict(o)

    def order_by_client_id(self, cid):
        return next((dict(o) for o in self.orders_ if o["client_order_id"] == cid), None)

    def orders(self, after, status="all"):
        return [dict(o) for o in self.orders_]

    def open_orders(self):
        return [dict(o) for o in self.orders_ if o["status"] == "new"
                or any(l["status"] == "new" for l in o.get("legs") or [] if o.get("order_class") != "mleg")]

    def positions(self):
        nets = leg_nets(self.orders_)
        for s, q in self.extra_positions.items():
            nets[s] = nets.get(s, 0) + q
        return [{"symbol": s, "qty": str(abs(q)), "side": "long" if q > 0 else "short"}
                for s, q in nets.items() if q]

    # ---- shares (strategy D breakout)
    def _stock_order(self, cid, symbol, qty, side, typ, price=None, cls="simple", legs=None, status="new"):
        if any(o["client_order_id"] == cid for o in self.orders_):
            raise BrokerError("HTTP 422 client_order_id must be unique")
        o = {"id": str(uuid.uuid4()), "client_order_id": cid, "symbol": symbol, "qty": str(qty), "side": side,
             "type": typ, "order_class": cls, "status": status, "filled_qty": "0", "filled_avg_price": None,
             "limit_price": f"{price:.2f}" if typ == "limit" and price else None,
             "stop_price": f"{price:.2f}" if typ == "stop" and price else None,
             "submitted_at": self.now().isoformat(), "filled_at": None, "legs": legs}
        return o

    def _fill_stock(self, o, price):
        o.update(status="filled", filled_qty=o["qty"], filled_avg_price=f"{price:.2f}", filled_at=self.now().isoformat())

    def submit_bracket(self, symbol, qty, side, take_profit, stop_loss, client_order_id):
        assert self.paper_checked
        self.calls.append(("bracket", symbol, qty, side, take_profit, stop_loss))
        exit_side = "sell" if side == "buy" else "buy"
        tp = self._stock_order(client_order_id + "-tp", symbol, qty, exit_side, "limit", take_profit)
        sl = self._stock_order(client_order_id + "-sl", symbol, qty, exit_side, "stop", stop_loss)
        o = self._stock_order(client_order_id, symbol, qty, side, "market", cls="bracket", legs=[tp, sl])
        self._fill_stock(o, self.latest_price(symbol))
        self.orders_.append(o)
        return dict(o)

    def hit_leg(self, kind, price):
        """Test helper: the bracket's stop ('sl') or target ('tp') fills; the other is canceled."""
        for o in self.orders_:
            for l in o.get("legs") or []:
                if l["client_order_id"].endswith("-" + kind) and l["status"] == "new":
                    self._fill_stock(l, price)
                    for other in o["legs"]:
                        if other is not l:
                            other["status"] = "canceled"

    def submit_market(self, symbol, qty, side, client_order_id):
        self.calls.append(("market", symbol, qty, side))
        o = self._stock_order(client_order_id, symbol, qty, side, "market")
        self._fill_stock(o, self.latest_price(symbol))
        self.orders_.append(o)
        return dict(o)

    def intraday_bars(self, symbol, day, timeframe="30Min", feed="iex", end=None):
        self.calls.append(("bars", symbol, feed))
        rows = self.intraday.get(symbol, [])
        df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
        if len(df):
            df["ts"] = pd.to_datetime(df.ts).dt.tz_localize(NY)
            df = df[df.ts + pd.Timedelta(minutes=30) <= self.now().tz_convert(NY)]
        return df.reset_index(drop=True)

    # helper for tests: a filled order from an earlier day
    def add_filled(self, cid, legs, net, day, leg_prices):
        o = self._new(cid, legs, net, 1)
        o.update(status="filled", filled_qty="1", filled_avg_price=f"{net:.2f}",
                 submitted_at=f"{day}T20:35:00+00:00", filled_at=f"{day}T20:35:05+00:00")
        for l in o["legs"]:
            l["filled_qty"] = "1"
            l["filled_avg_price"] = f"{leg_prices[l['symbol']]:.2f}"
        return o
