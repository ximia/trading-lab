"""Strategy E "Research": places and manages the trades Claude plans each evening (GitHub Actions, no AI).

Claude's evening research session writes plans/E.json (format below) after studying news, market
structure and candlesticks. This script does the mechanical part, a few times a day:
  ENTRIES (30+ min after the open, on plan day): for each idea, a call or put DEBIT spread, expiration
          closest to 45 days (30-60); buy ~0.60 delta, sell ~0.30 delta, moved closer if needed so the
          cost fits the risk limit. Same fill steps as the trader (mid -> halfway -> natural -> cancel).
  EXITS   (every run): +50% of the debit (take profit), -50% (stop), 10 days to expiration, the plan's
          "proves it wrong" price, or Claude lists the trade in close_ids.
Limits: $500 risk per trade, 3 open, $1,500 open risk (lab/config.py RESEARCH).

plans/E.json
  {"for_date": "2026-12-07", "written": "...",
   "ideas": [{"ticker": "NVDA", "structure": "call_debit", "max_risk_usd": 400,
              "invalidation": {"below": 170.0}, "thesis": "one or two lines"}],
   "close_ids": ["res-NVDA-20261208-open"]}

    python -m lab.research            # mode from trader-mode.txt (live / dry-run)
"""
import argparse
import json
import math
import os
import sys
import time
from datetime import timedelta

import pandas as pd

from lab import config as C, ledger, notify
from lab.broker import Alpaca, BrokerError, NotPaperError
from lab.positions import base_id, parse_occ, spread_book
from lab.trader import Run, Skip, bid_ask, default_mode, implied_delta, spread_prices

NY = "America/New_York"
R = C.RESEARCH
PLAN, OPEN = "plans/E.json", "plans/E_open.json"


def _load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)


class Research:
    def __init__(self, broker, mode, repo=".", sleep=time.sleep, now=None):
        self.b, self.mode, self.repo, self.sleep = broker, mode, repo, sleep
        self._now = now or (lambda: pd.Timestamp.now(tz="UTC"))
        self.log, self.problems = [], []

    @property
    def live(self):
        return self.mode == "live"

    def say(self, line):
        self.log.append(line)
        print(line)

    def path(self, p):
        return os.path.join(self.repo, p)

    def run(self):
        self.b.assert_paper()
        clock = self.b.clock()
        if not clock["is_open"]:
            print("Market closed. Nothing to do.")
            return False
        now = pd.Timestamp(clock["timestamp"]).tz_convert(NY)
        self.today = now.date()
        self.next_close = pd.Timestamp(clock["next_close"]).tz_convert("UTC")
        cal = self.b.calendar(self.today, self.today)
        open_t = (cal[0].get("open") or "09:30") if cal else "09:30"
        mins_open = (now - pd.Timestamp(f"{self.today} {open_t}", tz=NY)).total_seconds() / 60
        mins_left = (self.next_close - now.tz_convert("UTC")).total_seconds() / 60
        self.ex = Run(self.b, self.mode, repo=self.repo, sleep=self.sleep, now=self._now)
        self.ex.next_close = self.next_close
        self.orders = self.b.orders(after=C.ORDERS_SINCE)
        self.plan = _load(self.path(PLAN), {})
        self.open_info = _load(self.path(OPEN), {})
        self.manage_exits()
        if mins_open >= 30 and mins_left >= 15 and str(self.today) >= R["start"]:
            self.place_entries()
        self.problems += self.ex.problems
        if self.live:
            _save(self.path(OPEN), self.open_info)
        return bool(self.log)

    # ------------------------------------------------------------------ exits
    def manage_exits(self):
        book = spread_book(self.orders)
        close_ids = {base_id(x) for x in self.plan.get("close_ids", [])}
        for sp in [x for x in book["open"] if x["tag"] == R["tag"]]:
            op = sp["open_order"] or {}
            oid = base_id(op.get("client_order_id", ""))
            info = self.open_info.get(oid, {})
            legs = [{"symbol": l["symbol"], "side": "buy" if l["net"] < 0 else "sell",
                     "position_intent": "buy_to_close" if l["net"] < 0 else "sell_to_close"} for l in sp["legs"]]
            try:
                mid, nat = spread_prices(legs, self.b.option_quotes([l["symbol"] for l in legs]))
            except (Skip, BrokerError) as e:
                self.problems.append({"severity": "medium", "what": f"E {sp['ticker']}: no quotes to check exits",
                                      "evidence": str(e)})
                continue
            value = -mid                                     # what the spread is worth now (closing = selling)
            debit = sp["entry_net"] or 0
            pnl_pct = value / debit - 1 if debit > 0 else 0
            dte = (sp["expiration"] - self.today).days if sp["expiration"] else 99
            reasons = []
            if pnl_pct >= R["take_profit"]:
                reasons.append(f"take profit ({pnl_pct:+.0%})")
            if pnl_pct <= -R["stop_loss"]:
                reasons.append(f"stop ({pnl_pct:+.0%})")
            if dte <= R["exit_dte"]:
                reasons.append(f"{dte} days left")
            inv = info.get("invalidation") or {}
            if inv:
                px = self.b.latest_price(sp["ticker"])
                if "below" in inv and px < float(inv["below"]):
                    reasons.append(f"price {px:.2f} under {inv['below']} (thesis wrong)")
                if "above" in inv and px > float(inv["above"]):
                    reasons.append(f"price {px:.2f} over {inv['above']} (thesis wrong)")
            if oid in close_ids:
                reasons.append("Claude's research says close")
            if not reasons:
                continue
            why = ", ".join(reasons)
            cid = f"{R['tag']}-{sp['ticker']}-{self.today:%Y%m%d}-close"
            res = self.ex.execute(cid, legs, int(sp["qty"]), risk_fn=None)
            if res.get("order") and self.live:
                o = res["order"]
                exn = float(o.get("filled_avg_price") or 0)
                pnl = round(-(debit + exn) * 100 * sp["qty"], 2)
                ledger.record_close(R["tag"], sp["ticker"], op.get("client_order_id", ""), str(self.today),
                                    ledger.price_text(exn), pnl, o.get("client_order_id", cid),
                                    ledger.fill_text(o, closing=True), f"closed: {why}",
                                    {"opened": (op.get("filled_at") or "")[:10], "strategy_tag": R["tag"],
                                     "ticker": sp["ticker"], "structure": ledger.STRUCTURE.get(sp["kind"], ""),
                                     "entry_price": ledger.price_text(debit), "order_ids": op.get("client_order_id", ""),
                                     "account": "alpaca-paper (E Research $5,000 virtual)"},
                                    path=self.path(ledger.PATH))
                self.open_info.pop(oid, None)
                self.say(f"E closed {sp['ticker']} ({why}): {res['result']}, P/L ${pnl:,.2f}")
            else:
                self.say(f"E {sp['ticker']} close ({why}): {res['result']}")

    # ------------------------------------------------------------------ entries
    def place_entries(self):
        if self.plan.get("for_date") != str(self.today):
            return
        book = spread_book(self.orders)
        mine = [x for x in book["open"] if x["tag"] == R["tag"]]
        attempted = {base_id(o.get("client_order_id")) for o in self.orders}
        for idea in self.plan.get("ideas", [])[:3]:
            t, st = str(idea.get("ticker", "")).upper(), idea.get("structure")
            cid = f"{R['tag']}-{t}-{self.today:%Y%m%d}-open"
            if cid in attempted:
                continue
            if t not in R["universe"] or st not in R["structures"]:
                self.say(f"E idea {t} {st} skipped: not allowed (universe/structure rules)")
                continue
            if any(x["ticker"] == t for x in mine):
                self.say(f"E idea {t} skipped: already has an E trade on {t}")
                continue
            if len(mine) >= R["max_open"]:
                self.say(f"E idea {t} skipped: {len(mine)} E trades open (max {R['max_open']})")
                continue
            open_risk = sum(x["risk_usd"] or 0 for x in mine)
            cap = min(float(idea.get("max_risk_usd") or R["max_risk_per_trade"]), R["max_risk_per_trade"],
                      R["max_open_risk"] - open_risk)
            if cap < 50:
                self.say(f"E idea {t} skipped: only ${cap:.0f} of E's open-risk budget left")
                continue
            try:
                broken = self.invalidated(t, idea.get("invalidation") or {})
                if broken:
                    self.say(f"E idea {t} skipped: {broken} before entry (thesis already wrong)")
                    continue
                spec = self.pick(t, st, cap)
            except (Skip, BrokerError) as e:
                self.say(f"E idea {t} skipped: {e}")
                continue

            def risk_fn(limit, cap=cap):
                if limit <= 0:
                    return None, "priced as a credit, not a debit"
                risk = round(limit * 100, 2)
                return (risk, "") if risk <= cap else (None, f"cost ${risk:.0f} over the ${cap:.0f} limit")

            res = self.ex.execute(cid, spec["legs"], 1, risk_fn)
            self.say(f"E {t} {spec['label']} ({spec['dte']}d): {res['result']} {res.get('price', '')}".rstrip())
            o = res.get("order")
            if o and self.live:
                debit = float(o.get("filled_avg_price") or 0)
                ledger.add_open({
                    "opened": str(self.today), "closed": "", "strategy_tag": R["tag"], "ticker": t,
                    "structure": ledger.STRUCTURE[st], "legs": f"{spec['label']}: {ledger.fill_text(o)}", "qty": "1",
                    "entry_price": ledger.price_text(debit), "exit_price": "", "max_risk_usd": f"{debit * 100:.0f}",
                    "pnl_usd": "", "account": "alpaca-paper (E Research $5,000 virtual)",
                    "order_ids": o.get("client_order_id", cid),
                    "notes": ("thesis: " + str(idea.get("thesis", ""))[:200] + "; invalidation "
                              + json.dumps(idea.get("invalidation") or {}))}, path=self.path(ledger.PATH))
                self.open_info[cid] = {"invalidation": idea.get("invalidation") or {},
                                       "thesis": str(idea.get("thesis", ""))[:300], "opened": str(self.today)}
                mine.append({"ticker": t, "risk_usd": debit * 100})

    def invalidated(self, ticker, inv):
        """Text like 'price 180.00 over 177.0' if the live price is already past the plan's invalidation."""
        if not inv:
            return ""
        px = self.b.latest_price(ticker)
        if "below" in inv and px < float(inv["below"]):
            return f"price {px:.2f} under {inv['below']}"
        if "above" in inv and px > float(inv["above"]):
            return f"price {px:.2f} over {inv['above']}"
        return ""

    def pick(self, ticker, structure, cap):
        typ = "call" if structure == "call_debit" else "put"
        price = self.b.latest_price(ticker)
        lo, hi = (price * 0.80, price * 1.25)
        snaps = self.b.option_snapshots(ticker, typ, expiration_gte=self.today + timedelta(days=R["min_dte"]),
                                        expiration_lte=self.today + timedelta(days=R["max_dte"]),
                                        strike_gte=math.floor(lo), strike_lte=math.ceil(hi))
        exps = sorted({parse_occ(s)[1] for s in snaps if parse_occ(s)})
        if not exps:
            raise Skip(f"no {typ} expirations {R['min_dte']}-{R['max_dte']} days out")
        exp_ = min(exps, key=lambda e: (abs((e - self.today).days - R["target_dte"]), e))
        dte = (exp_ - self.today).days
        chain = {}
        for sym, s in snaps.items():
            p = parse_occ(sym)
            if not p or p[1] != exp_:
                continue
            d = (s.get("greeks") or {}).get("delta")
            q = s.get("latestQuote") or {}
            if d is None:
                try:
                    b_, a_ = bid_ask(q)
                    d = implied_delta(typ, price, p[3], dte / 365, (b_ + a_) / 2)
                except Skip:
                    d = None
            if d is not None:
                chain[p[3]] = (sym, abs(d), q)
        if len(chain) < 2:
            raise Skip(f"not enough contracts with deltas for {exp_}")
        k_long = min(chain, key=lambda k: abs(chain[k][1] - R["long_delta"]))
        k_short0 = min(chain, key=lambda k: abs(chain[k][1] - R["short_delta"]))
        # short strikes from the ~0.30 delta one toward the long strike (narrower = cheaper)
        if typ == "call":
            shorts = sorted([k for k in chain if k_long < k <= max(k_short0, k_long + 1)], reverse=True)
        else:
            shorts = sorted([k for k in chain if min(k_short0, k_long - 1) <= k < k_long])
        for k_short in shorts:
            legs = [{"symbol": chain[k_long][0], "side": "buy", "position_intent": "buy_to_open"},
                    {"symbol": chain[k_short][0], "side": "sell", "position_intent": "sell_to_open"}]
            try:
                mid, nat = spread_prices(legs, {chain[k_long][0]: chain[k_long][2], chain[k_short][0]: chain[k_short][2]})
            except Skip:
                continue
            # a debit spread is worth at most its width: paying that much or more at natural can't make money
            # (Dec 11 audit: wide single-stock quotes made $5 spreads cost $5.41-9.74 at natural)
            if 0 < nat * 100 <= cap and nat < abs(k_short - k_long):
                label = f"{exp_:%b %d %Y} {k_long:g}/{k_short:g} {typ}s"
                return {"legs": legs, "dte": dte, "label": label}
        raise Skip(f"no {typ} debit spread on {exp_} costs under ${cap:.0f} (and under its width) at natural")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["live", "dry-run"], default=default_mode())
    a = ap.parse_args(argv)
    try:
        r = Research(Alpaca(), a.mode)
        acted = r.run()
    except NotPaperError as e:
        notify.push("Lab E STOPPED: not a paper account", str(e), priority="urgent")
        return 1
    except Exception as e:
        notify.push("Lab E (research) crashed", f"{type(e).__name__}: {str(e)[:300]}", priority="high")
        raise
    if acted:
        text = "\n".join(r.log)
        os.makedirs("runs", exist_ok=True)
        with open(os.path.join("runs", f"{r.today}-research.md"), "a") as f:
            f.write(f"- {pd.Timestamp.now(tz=NY):%H:%M} ET ({r.mode}): " + "\n- ".join(r.log) + "\n")
        notify.summary(text)
        notify.push(f"Lab E Research{' (DRY RUN)' if not r.live else ''}", text + "\nPaper trading only.")
    for p in r.problems:
        print(f"[{p['severity']}] {p['what']} {p['evidence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
