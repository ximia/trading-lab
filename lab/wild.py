"""Strategy D "Wild", intraday part: SPY first-hour breakout in shares (GitHub Actions, every 15 minutes).

Rules (lab/orb.py, round-1 "weak pass": profit factor 1.13 on unseen data, a trade on most days):
  RANGE  first hour, 9:30-10:30 ET (6:30-7:30 AM PT)
  ENTRY  the first later hourly bar that CLOSES above the range (buy) or below it (short), entered
         when that bar has just finished; no entries after the 2:30-3:30 PM ET bar; one trade a day
  STOP   middle of the range       TARGET  2x the risk       EXIT  stop, target, or ~20 min before the close
Size: lose about $150 if the stop is hit, at most $20,000 of SPY (4x D's $5,000 bankroll).
Before any new trade it asks lab/wild_learn.py (bench, daily loss stop, account floor).

    python -m lab.wild                # mode from trader-mode.txt (live / dry-run)
"""
import argparse
import math
import os
import sys
import time

import pandas as pd

from lab import config as C, ledger, notify, wild_learn
from lab.broker import Alpaca, BrokerError, NotPaperError
from lab.orb import state_from_bars
from lab.positions import base_id, leg_nets, order_legs, tag_of
from lab.trader import default_mode

NY = "America/New_York"
W = C.WILD
WORKING = {"new", "accepted", "partially_filled", "held", "pending_new", "pending_replace", "accepted_for_bidding"}


def hour_blocks(bars, day):
    """30-minute (or finer) bars -> hourly blocks starting 9:30 ET, like the research data."""
    open_ = pd.Timestamp(f"{day} 09:30", tz=NY)
    b = bars[(bars.ts >= open_) & (bars.ts < open_ + pd.Timedelta(hours=6, minutes=30))]
    if b.empty:
        # typed empty frame: an untyped one crashed `blocks.ts + 1h <= now` at 9:30 ET (auditor, Dec 7)
        return pd.DataFrame({"ts": pd.Series(dtype=f"datetime64[ns, {NY}]"),
                             **{c: pd.Series(dtype=float) for c in ["open", "high", "low", "close"]}})
    k = ((b.ts - open_) // pd.Timedelta(hours=1)).astype(int)
    g = b.groupby(k)
    return pd.DataFrame({"ts": [open_ + pd.Timedelta(hours=int(i)) for i in g.open.first().index],
                         "open": g.open.first().values, "high": g.high.max().values,
                         "low": g.low.min().values, "close": g.close.last().values}).reset_index(drop=True)


class Wild:
    def __init__(self, broker, mode, repo=".", sleep=time.sleep):
        self.b, self.mode, self.repo, self.sleep = broker, mode, repo, sleep
        self.tag, self.ticker = W["breakout_tag"], W["breakout_ticker"]
        self.log = []

    @property
    def live(self):
        return self.mode == "live"

    def say(self, line):
        self.log.append(line)
        print(line)

    def run(self):
        self.b.assert_paper()
        clock = self.b.clock()
        if not clock["is_open"]:
            print("Market closed. Nothing to do.")
            return False
        now = pd.Timestamp(clock["timestamp"]).tz_convert(NY)
        self.now, self.today = now, now.date()
        self.mins_left = (pd.Timestamp(clock["next_close"]).tz_convert(NY) - now).total_seconds() / 60
        orders = [o for o in self.b.orders(after=C.ORDERS_SINCE) if tag_of(o.get("client_order_id")) == self.tag]
        self.orders = orders
        today_orders = [o for o in orders if pd.Timestamp(o["submitted_at"]).tz_convert(NY).date() == self.today]
        net = leg_nets(orders).get(self.ticker, 0)
        entry = next((o for o in today_orders if base_id(o["client_order_id"]).endswith("-open")
                      and float(o.get("filled_qty") or 0) > 0), None)
        carried = net != 0 and entry is None
        if self.mins_left <= W["flatten_minutes"] or carried:
            if net != 0:
                self.flatten(net, "left over from an earlier day" if carried else "end of day")
            self.log_exit()
            return bool(self.log)
        if entry is not None:
            if net == 0:
                self.log_exit()                   # stop or target already hit
            return bool(self.log)
        if any(base_id(o["client_order_id"]).endswith("-open") for o in today_orders):
            return False                          # tried today and didn't fill: one try a day
        return self.look_for_entry()

    # ------------------------------------------------------------------ entry
    def look_for_entry(self):
        start = next(s.get("start", C.START) for s in C.STRATEGIES if s["key"] == W["key"])
        if str(self.today) < start:
            print(f"D starts {start}. Nothing to do.")
            return False
        bars = self.b.intraday_bars(self.ticker, self.today)
        blocks = hour_blocks(bars, self.today)
        done = blocks[blocks.ts + pd.Timedelta(hours=1) <= self.now]
        st = state_from_bars(done, self.today)
        if st.get("status") != "breakout" or not st.get("signal_is_latest_bar"):
            print(f"No fresh breakout: {st.get('status')}")
            return False
        signal_end = done.ts.iloc[-1] + pd.Timedelta(hours=1)
        if (self.now - signal_end) > pd.Timedelta(minutes=30):
            self.say(f"D breakout {st['side']} at {st['signal_bar']} seen too late "
                     f"({(self.now - signal_end).seconds // 60} min); skipped")
            return True
        why = wild_learn.blocked("breakout", self.today, ledger.read(os.path.join(self.repo, ledger.PATH)))
        if why:
            self.say(f"D breakout {st['side']} skipped: {why}")
            return True
        long = st["side"] == "long"
        ibs = [o for o in self.b.orders(after=C.ORDERS_SINCE) if tag_of(o.get("client_order_id")) == W["ibs_tag"]]
        ibs_held = leg_nets(ibs).get(self.ticker, 0)
        if ibs_held and not long:
            # a short sale while D's IBS part is long the same stock would flip the account's position
            self.say(f"D breakout short skipped: D's IBS part holds {ibs_held:g} {self.ticker}")
            return True
        price = self.b.latest_price(self.ticker)
        if (long and price <= st["range_high"]) or (not long and price >= st["range_low"]):
            self.say(f"D breakout {st['side']}: price {price:.2f} is back inside the range; skipped")
            return True
        stop = st["stop"]
        per_share = abs(price - stop)
        qty = min(math.floor(W["breakout_risk_usd"] / per_share) if per_share > 0.05 else 0,
                  math.floor(W["breakout_max_notional"] / price))
        if qty < 1:
            self.say(f"D breakout {st['side']}: stop too close or too far (risk/share {per_share:.2f}); skipped")
            return True
        target = round(price + 2 * per_share if long else price - 2 * per_share, 2)
        cid = f"{self.tag}-{self.ticker}-{self.today:%Y%m%d}-open"
        plan = (f"{'BUY' if long else 'SHORT'} {qty} {self.ticker} near {price:.2f}, stop {stop:.2f}, "
                f"target {target:.2f}, risk ${qty * per_share:,.0f}")
        if not self.live:
            self.say(f"DRY RUN D breakout: would {plan}")
            return True
        try:
            o = self.b.submit_bracket(self.ticker, qty, "buy" if long else "sell", target, stop, cid)
        except BrokerError as e:
            self.say(f"ERROR D breakout order rejected: {str(e)[:200]}")
            return True
        for _ in range(12):
            o = self.b.get_order(o["id"])
            if o.get("status") == "filled":
                break
            self.sleep(5)
        if o.get("status") != "filled":
            self.say(f"D breakout order not filled yet (status {o.get('status')}): {plan}")
            return True
        fill = float(o["filled_avg_price"])
        risk = qty * abs(fill - stop)
        ledger.add_open({
            "opened": str(self.today), "closed": "", "strategy_tag": self.tag, "ticker": self.ticker,
            "structure": f"shares {'long' if long else 'short'} (first-hour breakout)",
            "legs": f"{'bought' if long else 'shorted'} {qty} at {fill:.2f}; stop {stop:.2f}; target {target:.2f}",
            "qty": str(qty), "entry_price": f"{fill:.2f}", "exit_price": "", "max_risk_usd": f"{risk:.0f}",
            "pnl_usd": "", "account": "alpaca-paper (D Wild $5,000 virtual)", "order_ids": cid,
            "notes": f"range {st['range_low']}-{st['range_high']}, signal bar {st['signal_bar']}; GitHub Actions wild"},
            path=os.path.join(self.repo, ledger.PATH))
        self.say(f"D breakout: {'bought' if long else 'shorted'} {qty} {self.ticker} at {fill:.2f}, "
                 f"stop {stop:.2f}, target {target:.2f}, risk ${risk:,.0f}")
        return True

    # ------------------------------------------------------------------ exits
    def flatten(self, net, why):
        if not self.live:
            self.say(f"DRY RUN D breakout: would close {abs(net):g} {self.ticker} ({why})")
            return
        for o in self.orders:                     # cancel the bracket's working stop/target first
            for x in [o] + list(o.get("legs") or []):
                if x.get("status") in WORKING:
                    try:
                        self.b.cancel(x["id"])
                    except BrokerError:
                        pass
        self.sleep(3)
        cid = f"{self.tag}-{self.ticker}-{self.today:%Y%m%d}-flat"
        try:
            o = self.b.submit_market(self.ticker, abs(net), "sell" if net > 0 else "buy", cid)
        except BrokerError as e:
            self.say(f"ERROR could not close D breakout {abs(net):g} {self.ticker}: {str(e)[:200]}")
            return
        for _ in range(12):
            o = self.b.get_order(o["id"]) if o and o.get("id") else o
            if not o or o.get("status") == "filled":
                break
            self.sleep(5)
        self.orders = [x for x in self.b.orders(after=C.ORDERS_SINCE) if tag_of(x.get("client_order_id")) == self.tag]
        self.say(f"D breakout: closed {abs(net):g} {self.ticker} ({why})")

    def log_exit(self):
        """Fill in the ledger row once the day's breakout trade is flat."""
        if not self.live:
            return
        path = os.path.join(self.repo, ledger.PATH)
        for entry in [o for o in self.orders if base_id(o["client_order_id"]).endswith("-open")
                      and float(o.get("filled_qty") or 0) > 0]:
            day = entry["client_order_id"].split("-")[2]
            same_day = [o for o in self.orders if o["client_order_id"].split("-")[2] == day]
            if leg_nets(same_day).get(self.ticker, 0) != 0:
                continue                          # still open
            row = ledger.find_open_row(ledger.read(path), self.tag, self.ticker, entry["client_order_id"])
            if row is not None and row.get("closed"):
                continue                          # already logged
            side = entry["side"]
            exits = [l for o in same_day for l in order_legs(o) if l["side"] != side]
            q = sum(l["qty"] for l in exits)
            if not q:
                continue
            ex = sum(l["price"] * l["qty"] for l in exits) / q
            en = float(entry["filled_avg_price"])
            pnl = round((ex - en) * q * (1 if side == "buy" else -1), 2)
            ledger.record_close(self.tag, self.ticker, entry["client_order_id"],
                                str(pd.Timestamp(entry["submitted_at"]).tz_convert(NY).date()), f"{ex:.2f}", pnl,
                                ", ".join(o["client_order_id"] for o in same_day if o is not entry),
                                f"exit at {ex:.2f}", "closed by stop/target/end of day",
                                {"opened": str(pd.Timestamp(entry["submitted_at"]).tz_convert(NY).date()),
                                 "strategy_tag": self.tag, "ticker": self.ticker, "qty": str(int(q)),
                                 "entry_price": f"{en:.2f}", "account": "alpaca-paper (D Wild $5,000 virtual)",
                                 "order_ids": entry["client_order_id"], "structure": "shares (first-hour breakout)"},
                                path=path)
            self.say(f"D breakout trade closed at {ex:.2f}: P/L ${pnl:,.2f}")
        wild_learn.write_scoreboard(self.today, self.repo)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["live", "dry-run"], default=default_mode())
    a = ap.parse_args(argv)
    try:
        w = Wild(Alpaca(), a.mode)
        acted = w.run()
    except NotPaperError as e:
        notify.push("Lab D STOPPED: not a paper account", str(e), priority="urgent")
        return 1
    except Exception as e:
        notify.push("Lab D (wild) crashed", f"{type(e).__name__}: {str(e)[:300]}", priority="high")
        raise
    if acted and w.log:
        text = "\n".join(w.log)
        os.makedirs("runs", exist_ok=True)
        with open(os.path.join("runs", f"{w.today}-wild.md"), "a") as f:
            f.write(f"- {w.now:%H:%M} ET ({w.mode}): " + "\n- ".join(w.log) + "\n")
        notify.summary(text)
        bad = any(l.startswith("ERROR") for l in w.log)
        notify.push(f"Lab D Wild{' (DRY RUN)' if not w.live else ''}", text + "\nPaper trading only.",
                    priority="high" if bad else "default")
    return 0


if __name__ == "__main__":
    sys.exit(main())
