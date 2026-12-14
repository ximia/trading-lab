"""Self-checks after every trader run (and on demand): the script grades its own work.

Checks
  1. Leftover orders: lab orders still open after the run.
  2. Positions: Alpaca's positions match what the filled orders add up to.
  3. Open spreads vs the rules: right tickers, structure, width, qty, risk, not about to expire,
     and the rules still say "in a trade".
  4. Today's fills vs signals: every open had an entry signal; expiration 10-18 days out.
  5. Missed signals: an entry signal with no trade and no logged reason.
  6. Ledger vs Alpaca: every lab trade is in ledger/trades.csv with matching prices and P/L.

Problems go to notes/ALERTS.md (newest first) and runs/last_checks.json; the trader pushes
high/medium ones to C's phone. The AI watchdog reads ALERTS.md.

    python -m lab.checks        # run the checks now (read-only)
"""
import json
import os
import sys
from datetime import timedelta

import pandas as pd

from lab import config as C, ledger
from lab.broker import Alpaca, BrokerError
from lab.positions import base_id, leg_nets, parse_occ, spread_book, tag_of

SEV_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}
ALERTS = "notes/ALERTS.md"
ALERTS_HEADER = ("# Alerts from the scripts (newest first)\n\n"
                 "Written by lab/checks.py after every trader run that finds a problem. The AI watchdog reads\n"
                 "this file: it fixes bugs (and logs them in AUDIT_LOG.md), and asks C about anything else.\n"
                 "Severity: high = money or rules at risk; medium = records wrong or a step failed; low = note.\n")
OPEN_STATUSES = {"new", "accepted", "partially_filled", "held", "pending_new", "pending_replace",
                 "accepted_for_bidding", "pending_cancel"}


def _p(sev, what, evidence=""):
    return {"severity": sev, "what": what, "evidence": evidence}


def run_checks(broker, orders, signals, today, trading_days, mode, actions=(), ledger_path=None):
    ledger_path = ledger_path or ledger.PATH
    live = mode == "live"
    late = "high" if live else "low"     # in a dry run, planned closes didn't really happen
    out = []
    try:
        positions = broker.positions()
        open_orders = broker.open_orders()
    except BrokerError as e:
        return [_p("high", "Checks could not read Alpaca positions/orders", str(e))]
    book = spread_book(orders)

    # 1. leftover orders
    for o in open_orders:
        t = tag_of(o.get("client_order_id"))
        if t in C.LAB_TAGS or t == "orb":       # (D breakout and E orders are managed by their own scripts)
            out.append(_p("high", f"Order still open after the run: {o.get('client_order_id')}",
                          f"status {o.get('status')}, limit {o.get('limit_price')}"))

    # 2. positions vs filled orders
    have = {}
    for p in positions:
        q = abs(float(p.get("qty") or 0))
        have[p["symbol"]] = -q if p.get("side") == "short" or float(p.get("qty") or 0) < 0 else q
    want = leg_nets(orders)
    for sym in sorted(set(have) | set(want)):
        if abs(have.get(sym, 0) - want.get(sym, 0)) > 1e-9:
            out.append(_p("high", f"Alpaca position {sym} is {have.get(sym, 0):g}, orders add up to "
                                  f"{want.get(sym, 0):g}",
                          "expired/assigned option, manual trade, or a missed fill"))

    # 3. open spreads vs the rules
    def trading_days_until(d):
        return sum(1 for x in trading_days if today < x <= d)

    R = C.RESEARCH
    mine_e = [x for x in book["open"] if x["tag"] == R["tag"]]
    for sp in mine_e:
        name = f"E {sp['ticker']}"
        if sp["kind"] not in R["structures"]:
            out.append(_p("high", f"{name}: structure {sp['kind']} not allowed for E", str(sp["legs"])))
        if sp["risk_usd"] is not None and sp["risk_usd"] > R["max_risk_per_trade"] + 0.5:
            out.append(_p("high", f"{name}: risk ${sp['risk_usd']:.0f} over E's ${R['max_risk_per_trade']} limit"))
        if sp["expiration"] and (sp["expiration"] - today).days < R["exit_dte"] - 2:
            out.append(_p(late, f"{name}: {(sp['expiration'] - today).days} days left, should have closed at "
                                f"{R['exit_dte']}"))
    if len(mine_e) > R["max_open"]:
        out.append(_p("high", f"E: {len(mine_e)} open trades (max {R['max_open']})"))
    if sum(x["risk_usd"] or 0 for x in mine_e) > R["max_open_risk"] + 0.5:
        out.append(_p("high", f"E: open risk over ${R['max_open_risk']}"))
    for sp in book["open"]:
        if sp["tag"] not in C.TAG_TO_STRATEGY:
            continue
        s = C.TAG_TO_STRATEGY[sp["tag"]]
        name = f"{s['key']} {sp['tag']} {sp['ticker']}"
        if sp["ticker"] not in s["tickers"]:
            out.append(_p("high", f"{name}: ticker not allowed for strategy {s['key']}"))
        if sp["kind"] != C.TAG_KIND[sp["tag"]]:
            out.append(_p("high", f"{name}: structure is {sp['kind']}, expected {C.TAG_KIND[sp['tag']]}",
                          str(sp["legs"])))
            continue
        if abs((sp["width"] or 0) - s["width"]) > 1e-9:
            out.append(_p("high", f"{name}: width ${sp['width']:g}, expected ${s['width']}"))
        if sp["qty"] != C.QTY:
            out.append(_p("medium", f"{name}: quantity {sp['qty']:g}, expected {C.QTY}"))
        if sp["risk_usd"] is not None and sp["risk_usd"] > s["max_risk_per_spread"] + 0.5:
            out.append(_p("high", f"{name}: risk ${sp['risk_usd']:.0f} over the ${s['max_risk_per_spread']} limit"))
        if sp["expiration"] and trading_days_until(sp["expiration"]) <= C.CLOSE_IF_EXPIRES_WITHIN:
            out.append(_p(late, f"{name}: expires {sp['expiration']} and is still open"))
        sig = signals.get((sp["ticker"], s["version"]))
        if sig and (sig["exit_signal_today"] or not sig["rule_position_open"]):
            out.append(_p(late, f"{name}: rules say close (exit signal or no rule position) but it is still open"))
    for s in C.STRATEGIES:
        tags = {sp["tag"] for sp in s["spreads"]}
        mine = [x for x in book["open"] if x["tag"] in tags]
        risk = sum(x["risk_usd"] or 0 for x in mine)
        if s["max_open_risk"] and risk > s["max_open_risk"] + 0.5:
            out.append(_p("high", f"{s['key']}: open risk ${risk:.0f} over the ${s['max_open_risk']} limit"))
        if s["max_open_spreads"] and len(mine) > s["max_open_spreads"]:
            out.append(_p("high", f"{s['key']}: {len(mine)} open spreads (max {s['max_open_spreads']})"))

    # 4. today's opens vs signals
    for o in orders:
        t = tag_of(o.get("client_order_id"))
        if t not in C.LAB_TAGS or float(o.get("filled_qty") or 0) <= 0:
            continue
        if pd.Timestamp(o.get("filled_at")).tz_convert("America/New_York").date() != today:
            continue
        if not base_id(o["client_order_id"]).endswith("-open"):
            continue
        s = C.TAG_TO_STRATEGY[t]
        legs = o.get("legs") or []
        p = parse_occ(legs[0]["symbol"]) if legs else None
        ticker = p[0] if p else "?"
        sig = signals.get((ticker, s["version"]))
        if sig is not None and not sig["entry_signal_today"]:
            out.append(_p("high", f"{o['client_order_id']}: opened without a {s['version']} entry signal",
                          f"RSI(2) {sig['rsi2']}"))
        if p and not (C.MIN_DTE <= (p[1] - today).days <= C.MAX_DTE):
            out.append(_p("medium", f"{o['client_order_id']}: expiration {(p[1] - today).days} days out "
                                    f"(rule {C.MIN_DTE}-{C.MAX_DTE})"))

    # 5. missed signals (live only: a dry run never trades)
    if live:
        explained = {(a["strategy"], a["ticker"]) for a in actions}
        for s in C.STRATEGIES:
            if s.get("retired"):
                continue
            tags = {sp["tag"] for sp in s["spreads"]}
            for t in s["tickers"]:
                sig = signals.get((t, s["version"]))
                if sig and sig["entry_signal_today"] and (s["key"], t) not in explained and \
                        not any(x["tag"] in tags and x["ticker"] == t for x in book["open"]):
                    out.append(_p("medium", f"{s['key']} {t}: entry signal but no trade and no reason logged"))

    # 5b. D IBS: a buy skipped for the open cap while the account holds fewer IBS positions (Dec 14 audit)
    if live:
        W = C.WILD
        ibs_open = sum(1 for q in leg_nets([o for o in orders
                                            if tag_of(o.get("client_order_id")) == W["ibs_tag"]]).values() if q)
        for a in actions:
            if a.get("strategy") == "D" and "IBS positions already open" in str(a.get("result")) and \
                    ibs_open < W["ibs_max_open"]:
                out.append(_p("medium", f"D IBS {a['ticker']}: buy skipped for the {W['ibs_max_open']}-open cap "
                                        f"but only {ibs_open} IBS position(s) are open after the run",
                              a.get("what", "")))

    # 6. ledger vs Alpaca fills
    rows = [r for r in ledger.read(ledger_path) if r.get("strategy_tag") in C.SPREAD_TAGS]
    start = pd.Timestamp(C.START).date()
    tracked = [(sp["open_order"], None) for sp in book["open"] if sp["open_order"]] + \
              [(c["open_order"], c) for c in book["closed"]]
    seen_rows = set()
    for op, closed in tracked:
        if pd.Timestamp(op.get("filled_at")).tz_convert("America/New_York").date() < start:
            continue
        row = ledger.find_open_row(rows, tag_of(op["client_order_id"]),
                                   (parse_occ(op["legs"][0]["symbol"]) or ["?"])[0], op["client_order_id"])
        if row is None:
            out.append(_p("medium", f"{op['client_order_id']}: filled in Alpaca but missing from the ledger"))
            continue
        seen_rows.add(id(row))
        want_entry = ledger.price_text(float(op.get("filled_avg_price") or 0))
        if row.get("entry_price", "").strip() != want_entry:
            out.append(_p("medium", f"{op['client_order_id']}: ledger entry '{row.get('entry_price')}', "
                                    f"Alpaca fill '{want_entry}'"))
        if closed:
            try:
                ok = row.get("closed") and abs(float(row.get("pnl_usd") or "nan") - closed["pnl_usd"]) <= 1
            except ValueError:
                ok = False
            if not ok:
                out.append(_p("medium", f"{op['client_order_id']}: ledger close/P&L doesn't match Alpaca",
                              f"ledger closed='{row.get('closed')}' pnl='{row.get('pnl_usd')}', "
                              f"Alpaca P/L {closed['pnl_usd']:.2f}"))
        elif row.get("closed"):
            out.append(_p("medium", f"{op['client_order_id']}: ledger says closed but Alpaca shows it open"))
    for r in rows:
        if id(r) not in seen_rows and r.get("opened", "") >= C.START:
            out.append(_p("medium", f"Ledger row with no matching Alpaca fill: {r.get('order_ids')}"))
    return out


def write_alerts(problems, source, path=ALERTS, when=None):
    """Add a dated section to notes/ALERTS.md (only when there are problems) and runs/last_checks.json."""
    when = when or pd.Timestamp.now(tz="America/Los_Angeles")
    worst = max((p["severity"] for p in problems), key=SEV_RANK.get, default="none")
    os.makedirs("runs", exist_ok=True)
    with open(os.path.join("runs", "last_checks.json"), "w") as f:
        json.dump({"when": f"{when:%Y-%m-%d %H:%M} PT", "source": source, "problems": len(problems),
                   "worst": worst}, f, indent=1)
    if not problems:
        return
    old = open(path).read() if os.path.exists(path) else ALERTS_HEADER
    head, sep, rest = old.partition("\n## ")
    if not sep:
        head, rest = old.rstrip("\n") + "\n", ""
    section = [f"## {when:%Y-%m-%d %H:%M} PT | {source} | {len(problems)} problem"
               f"{'s' if len(problems) != 1 else ''} (worst: {worst}) | status: open", ""]
    for p in sorted(problems, key=lambda p: -SEV_RANK[p["severity"]]):
        section.append(f"- [{p['severity']}] {p['what']}" + (f" ({p['evidence']})" if p["evidence"] else ""))
    new = head.rstrip("\n") + "\n\n" + "\n".join(section) + "\n" + (("\n## " + rest) if sep else "")
    with open(path, "w") as f:
        f.write(new)


def main():
    from lab import notify
    from lab.rsi2 import state_from_df
    b = Alpaca()
    b.assert_paper()
    clock = b.clock()
    now = pd.Timestamp(clock["timestamp"])
    today = now.tz_convert("America/New_York").date()
    trading_days = [pd.Timestamp(c["date"]).date() for c in b.calendar(today, today + timedelta(days=40))]
    signals = {}
    for s in C.STRATEGIES:
        for t in s["tickers"]:
            if (t, s["version"]) in signals:
                continue
            bars = b.daily_bars(t)
            st = s.get("start", C.START)
            if clock["is_open"]:
                signals[(t, s["version"])] = state_from_df(bars, b.latest_price(t), st, today, s["version"], t)
            else:       # after the close: use today's finished bar
                signals[(t, s["version"])] = state_from_df(bars, None, st, today + timedelta(days=1),
                                                           s["version"], t)
    orders = b.orders(after=C.ORDERS_SINCE)
    problems = run_checks(b, orders, signals, today, trading_days, "live")
    for p in problems:
        if p["what"].endswith("opened without a classic entry signal") or \
                p["what"].endswith("opened without a loose entry signal"):
            p["severity"] = "medium"      # recomputed after the fact; the live price may have differed
            p["evidence"] += " (rechecked with the official close)"
    write_alerts(problems, source="checks (manual)")
    md = ["# Self-checks", ""] + ([f"- [{p['severity']}] {p['what']} {p['evidence']}" for p in problems]
                                 or ["All checks passed."])
    notify.summary("\n".join(md))
    if any(p["severity"] in ("high", "medium") for p in problems):
        notify.push(f"Lab checks: {len(problems)} problem(s)",
                    "\n".join(f"[{p['severity']}] {p['what']}" for p in problems[:10]), priority="high")
    return 0


if __name__ == "__main__":
    sys.exit(main())
