"""Alpaca PAPER trading client for the GitHub Actions scripts (plain REST with `requests`, no SDK).

Safety
- The trading URL is hard-coded to Alpaca's PAPER endpoint. Live keys do not work there.
- Every script calls `assert_paper()` first. It refuses to go on unless /v2/account shows an
  active paper account (account number starting with "PA") that is not blocked.
- Keys come from the environment (GitHub repo secrets ALPACA_API_KEY / ALPACA_SECRET_KEY).
  They are never printed or written anywhere.
- Only GET requests are retried. Order requests are sent once; a lost reply is checked by client_order_id.

    python -m lab.broker check      # connection check: account, clock, stock and option data
"""
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

PAPER_URL = "https://paper-api.alpaca.markets"
DATA_URL = "https://data.alpaca.markets"
NY = "America/New_York"


class BrokerError(RuntimeError):
    pass


class NotPaperError(BrokerError):
    pass


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Alpaca:
    def __init__(self, key=None, secret=None, session=None, timeout=20):
        key = (key or os.environ.get("ALPACA_API_KEY", "")).strip()
        secret = (secret or os.environ.get("ALPACA_SECRET_KEY", "")).strip()
        if not key or not secret:
            raise BrokerError("Missing ALPACA_API_KEY or ALPACA_SECRET_KEY "
                              "(GitHub: Settings -> Secrets and variables -> Actions).")
        self.s = session or requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret,
                               "accept": "application/json"})
        self.timeout = timeout
        self.paper_checked = False

    # ------------------------------------------------------------------ plumbing
    def _req(self, method, base, path, params=None, body=None, ok=(200,)):
        url = base + path
        tries = 3 if method == "GET" else 1
        for attempt in range(tries):
            try:
                r = self.s.request(method, url, params=params, json=body, timeout=self.timeout)
            except requests.RequestException as e:
                if attempt + 1 < tries:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise BrokerError(f"{method} {path}: network error ({type(e).__name__})") from None
            if (r.status_code == 429 or r.status_code >= 500) and attempt + 1 < tries:
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code not in ok:
                raise BrokerError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
            return r.json() if r.content else None

    def _trade(self, method, path, **kw):
        return self._req(method, PAPER_URL, path, **kw)

    def _data(self, path, params=None):
        return self._req("GET", DATA_URL, path, params=params)

    # ------------------------------------------------------------------ account and safety
    def account(self):
        return self._trade("GET", "/v2/account")

    def assert_paper(self):
        """Return the account if it is a usable PAPER account; raise NotPaperError otherwise."""
        a = self.account()
        num = str(a.get("account_number") or "")
        if not num.startswith("PA"):
            raise NotPaperError("Account number does not look like a paper account (expected 'PA...'). "
                                "Placing nothing.")
        if a.get("status") != "ACTIVE":
            raise NotPaperError(f"Paper account status is {a.get('status')}, not ACTIVE.")
        for flag in ("trading_blocked", "account_blocked"):
            if a.get(flag):
                raise NotPaperError(f"Paper account has {flag} = true.")
        self.paper_checked = True
        return a

    def _require_paper(self):
        if not self.paper_checked:
            self.assert_paper()

    # ------------------------------------------------------------------ market calendar
    def clock(self):
        return self._trade("GET", "/v2/clock")

    def calendar(self, start, end):
        return self._trade("GET", "/v2/calendar", params={"start": str(start), "end": str(end)})

    # ------------------------------------------------------------------ orders and positions
    def orders(self, after, status="all"):
        """All orders submitted after `after` (ISO time), oldest first, multi-leg legs nested."""
        out, seen = [], set()
        cursor = after
        for _ in range(40):
            page = self._trade("GET", "/v2/orders", params={
                "status": status, "nested": "true", "limit": 500, "direction": "asc", "after": cursor})
            new = [o for o in page if o["id"] not in seen]
            for o in new:
                seen.add(o["id"])
            out += new
            if len(page) < 500 or not new:
                break
            cursor = page[-1]["submitted_at"]
        return out

    def open_orders(self):
        return self._trade("GET", "/v2/orders", params={"status": "open", "nested": "true", "limit": 500})

    def get_order(self, order_id):
        return self._trade("GET", f"/v2/orders/{order_id}", params={"nested": "true"})

    def order_by_client_id(self, client_order_id):
        try:
            return self._trade("GET", "/v2/orders:by_client_order_id",
                               params={"client_order_id": client_order_id})
        except BrokerError:
            return None

    def positions(self):
        return self._trade("GET", "/v2/positions")

    def submit_mleg(self, client_order_id, legs, limit_price, qty=1):
        """legs: [{symbol, side 'buy'|'sell', position_intent}]. limit_price > 0 = debit, < 0 = credit."""
        self._require_paper()
        body = {"order_class": "mleg", "qty": str(qty), "type": "limit", "time_in_force": "day",
                "limit_price": f"{limit_price:.2f}", "client_order_id": client_order_id,
                "legs": [{"symbol": l["symbol"], "ratio_qty": "1", "side": l["side"],
                          "position_intent": l["position_intent"]} for l in legs]}
        return self._trade("POST", "/v2/orders", body=body)

    def replace(self, order_id, limit_price, client_order_id):
        self._require_paper()
        return self._trade("PATCH", f"/v2/orders/{order_id}",
                           body={"limit_price": f"{limit_price:.2f}", "client_order_id": client_order_id})

    def cancel(self, order_id):
        self._require_paper()
        return self._trade("DELETE", f"/v2/orders/{order_id}", ok=(200, 204))

    def submit_market(self, symbol, qty, side, client_order_id):
        self._require_paper()
        return self._trade("POST", "/v2/orders", body={
            "symbol": symbol, "qty": str(qty), "side": side, "type": "market", "time_in_force": "day",
            "client_order_id": client_order_id})

    def submit_bracket(self, symbol, qty, side, take_profit, stop_loss, client_order_id):
        """Market entry with a take-profit limit and a stop-loss attached (shares, day order)."""
        self._require_paper()
        return self._trade("POST", "/v2/orders", body={
            "symbol": symbol, "qty": str(qty), "side": side, "type": "market", "time_in_force": "day",
            "order_class": "bracket", "client_order_id": client_order_id,
            "take_profit": {"limit_price": f"{take_profit:.2f}"}, "stop_loss": {"stop_price": f"{stop_loss:.2f}"}})

    # ------------------------------------------------------------------ market data
    def intraday_bars(self, symbol, day, timeframe="30Min", feed="iex", end=None):
        """Today's bars (real-time IEX feed on the free plan) as a DataFrame: ts (New York), OHLCV.
        feed="sip" (all exchanges) needs `end` 15+ minutes ago on the free plan."""
        start = pd.Timestamp(f"{day} 04:00", tz=NY).tz_convert("UTC")
        params = {"symbols": symbol, "timeframe": timeframe, "start": _iso(start), "feed": feed, "limit": 10000}
        if end is not None:
            params["end"] = _iso(pd.Timestamp(end).tz_convert("UTC"))
        r = self._data("/v2/stocks/bars", params=params)
        rows = (r.get("bars") or {}).get(symbol, [])
        if not rows:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
        df = pd.DataFrame(rows).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
        df["ts"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
        return df[["ts", "open", "high", "low", "close", "volume"]].sort_values("ts").reset_index(drop=True)

    def latest_price(self, symbol):
        r = self._data(f"/v2/stocks/{symbol}/trades/latest", params={"feed": "iex"})
        return float(r["trade"]["p"])

    def daily_bars(self, symbol, days=600, adjustment="all"):
        """Daily bars as a DataFrame in lab.data format. adjustment="all" (default): split- and
        dividend-adjusted; "split": split-adjusted only (like Yahoo's close column).
        SIP data (free plan allows it when it ends 15+ minutes ago); falls back to IEX."""
        end = datetime.now(timezone.utc) - timedelta(minutes=16)
        start = end - timedelta(days=days)
        last_err = None
        for feed in ("sip", "iex"):
            try:
                rows, token = [], None
                for _ in range(20):
                    params = {"symbols": symbol, "timeframe": "1Day", "start": _iso(start), "end": _iso(end),
                              "adjustment": adjustment, "feed": feed, "limit": 10000}
                    if token:
                        params["page_token"] = token
                    r = self._data("/v2/stocks/bars", params=params)
                    rows += (r.get("bars") or {}).get(symbol, [])
                    token = r.get("next_page_token")
                    if not token:
                        break
                if rows:
                    return bars_to_frame(rows, symbol)
                last_err = BrokerError(f"no daily bars for {symbol} ({feed})")
            except BrokerError as e:
                last_err = e
        raise last_err

    def option_snapshots(self, underlying, kind, expiration_gte=None, expiration_lte=None,
                         expiration=None, strike_gte=None, strike_lte=None):
        """{occ_symbol: snapshot} with latestQuote {bp, ap} and greeks {delta} when available."""
        params = {"type": kind, "limit": 1000}
        for k, v in (("expiration_date_gte", expiration_gte), ("expiration_date_lte", expiration_lte),
                     ("expiration_date", expiration), ("strike_price_gte", strike_gte),
                     ("strike_price_lte", strike_lte)):
            if v is not None:
                params[k] = str(v) if not isinstance(v, float) else f"{v:.2f}"
        out, token = {}, None
        for _ in range(20):
            if token:
                params["page_token"] = token
            r = self._data(f"/v1beta1/options/snapshots/{underlying}", params=params)
            out.update(r.get("snapshots") or {})
            token = r.get("next_page_token")
            if not token:
                break
        return out

    def option_quotes(self, symbols):
        """{occ_symbol: {bp, ap, ...}} latest quotes."""
        r = self._data("/v1beta1/options/quotes/latest", params={"symbols": ",".join(symbols)})
        return r.get("quotes") or {}


def bars_to_frame(rows, symbol):
    df = pd.DataFrame(rows).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df["ts"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    df["day"] = df.ts.dt.date
    df["adjclose"] = df["close"]          # adjustment=all: closes are already split/dividend adjusted
    df["symbol"] = symbol
    return df[["ts", "day", "open", "high", "low", "close", "volume", "adjclose", "symbol"]] \
        .sort_values("ts").drop_duplicates("day", keep="last").reset_index(drop=True)


# ---------------------------------------------------------------------- connection check
def check():
    """Connect with the repo-secret keys and confirm everything the scripts need works."""
    from lab import notify
    rows, ok = [], True

    def step(name, fn):
        nonlocal ok
        try:
            rows.append((name, "OK", fn()))
        except Exception as e:                                   # report the exact error, keep going
            ok = False
            rows.append((name, "FAILED", str(e)[:300]))

    try:
        b = Alpaca()
    except BrokerError as e:
        b, ok = None, False
        rows.append(("Keys present", "FAILED", str(e)))
    if b:
        rows.append(("Keys present", "OK", "both secrets set"))

        def acct():
            a = b.assert_paper()
            num = str(a.get("account_number", ""))
            return (f"paper account {num[:2]}...{num[-3:]}, status {a.get('status')}, "
                    f"options level {a.get('options_trading_level')}, equity ${float(a.get('equity', 0)):,.0f}")

        def clk():
            c = b.clock()
            return f"market {'open' if c['is_open'] else 'closed'}; next close {c['next_close']}"

        def stock():
            p = b.latest_price("SPY")
            d = b.daily_bars("SPY", days=30)
            return f"SPY last trade {p:.2f}; {len(d)} daily bars, last {d.day.iloc[-1]}"

        def opts():
            today = datetime.now(timezone.utc).date()
            snaps = b.option_snapshots("SPY", "put", expiration_gte=today + timedelta(days=10),
                                       expiration_lte=today + timedelta(days=18))
            with_greeks = sum(1 for s in snaps.values() if (s.get("greeks") or {}).get("delta") is not None)
            return f"{len(snaps)} SPY put snapshots 10-18 days out, {with_greeks} with delta"

        def ords():
            o = b.orders(after="2026-12-01T00:00:00Z")
            return f"{len(o)} orders since Dec 1"

        step("Paper account", acct)
        step("Market clock", clk)
        step("Stock data", stock)
        step("Option data", opts)
        step("Order history", ords)

    pushed = notify.push("Lab connection check: " + ("OK" if ok else "FAILED"),
                         "\n".join(f"{n}: {s}" for n, s, _ in rows),
                         priority="default" if ok else "high")
    rows.append(("Phone alert (ntfy)", "OK" if pushed else "SKIPPED",
                 "test message sent" if pushed else "NTFY_TOPIC secret not set or send failed"))
    md = ["# Connection check: " + ("OK" if ok else "FAILED"), "",
          "| Step | Result | Detail |", "| --- | --- | --- |"]
    md += [f"| {n} | {s} | {d} |" for n, s, d in rows]
    notify.summary("\n".join(md))
    return ok


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sys.exit(0 if check() else 1)
    print(__doc__)
