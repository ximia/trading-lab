"""Work out each strategy's spreads from its own filled Alpaca orders.

Alpaca merges positions by contract, and strategies can hold the same strikes, so positions alone
can't say which strategy owns what. Each lab order's client_order_id starts with its strategy tag
(e.g. bps-SPY-20261207-open-r1). Netting the filled legs of a tag's orders gives that tag's
open legs; pairing its open and close orders gives its closed trades and P/L.
"""
import re
from datetime import date

from lab.config import LAB_TAGS, OTHER_TAGS, SPREAD_TAGS, TAG_KIND


def parse_occ(sym):
    """SPY261218P00715000 -> ('SPY', date(2026,12,18), 'put', 715.0)."""
    m = re.fullmatch(r"([A-Z.]{1,6})(\d{6})([CP])(\d{8})", sym)
    if not m:
        return None
    root, ymd, cp, k = m.groups()
    return root, date(2000 + int(ymd[:2]), int(ymd[2:4]), int(ymd[4:])), \
        "put" if cp == "P" else "call", int(k) / 1000


def tag_of(client_order_id):
    t = (client_order_id or "").split("-")[0]
    return t if t in SPREAD_TAGS | OTHER_TAGS else None


def base_id(client_order_id):
    """bps-SPY-20261207-open-r2 -> bps-SPY-20261207-open."""
    return re.sub(r"-r\d+$", "", client_order_id or "")


def _f(x):
    return float(x) if x not in (None, "") else 0.0


def order_legs(o):
    """Filled legs of an order: [{symbol, side, intent, qty, price}] (works for single-leg too)."""
    if o.get("order_class") == "mleg":
        legs = o.get("legs") or []
    else:                                   # simple order, or bracket/oto/oco: the parent fill + its exit legs
        legs = [o] + list(o.get("legs") or [])
    out = []
    for l in legs:
        q = _f(l.get("filled_qty"))
        if q:
            out.append({"symbol": l["symbol"], "side": l["side"], "intent": l.get("position_intent") or "",
                        "qty": q, "price": _f(l.get("filled_avg_price"))})
    return out


def net_price(o):
    """Net fill price of a multi-leg order per spread: + debit, - credit."""
    if o.get("filled_avg_price") not in (None, ""):
        return float(o["filled_avg_price"])
    legs = order_legs(o)
    q = _f(o.get("filled_qty")) or 1
    return sum((l["price"] if l["side"] == "buy" else -l["price"]) * l["qty"] for l in legs) / q


def leg_nets(orders, tags=None):
    """{symbol: net contracts} from filled orders (+ long, - short). tags=None -> every order."""
    nets = {}
    for o in orders:
        if tags is not None and tag_of(o.get("client_order_id")) not in tags:
            continue
        for l in order_legs(o):
            nets[l["symbol"]] = nets.get(l["symbol"], 0) + (l["qty"] if l["side"] == "buy" else -l["qty"])
    return {s: q for s, q in nets.items() if abs(q) > 1e-9}


def _describe(legs, width_hint=None):
    """Classify a set of {symbol, net} legs on one underlying and expiration."""
    info = [(l, parse_occ(l["symbol"])) for l in legs]
    if len(info) != 2 or any(p is None for _, p in info):
        return "other", None, None
    (a, pa), (b, pb) = info
    qty = abs(a["net"])
    if abs(b["net"]) != qty or a["net"] * b["net"] > 0 or pa[2] != pb[2]:
        return "other", None, None
    short, long_ = (a, b) if a["net"] < 0 else (b, a)
    ks, kl = parse_occ(short["symbol"])[3], parse_occ(long_["symbol"])[3]
    if pa[2] == "put" and ks > kl:
        return "put_credit", ks - kl, qty
    if pa[2] == "call" and kl < ks:
        return "call_debit", ks - kl, qty
    if pa[2] == "put" and kl > ks:
        return "put_debit", kl - ks, qty
    return "other", abs(ks - kl), qty


def spread_book(orders, today=None):
    """Everything the scripts need about the lab's own spreads.

    Returns {"open": [...], "closed": [...]}:
      open:   tag, ticker, expiration, kind, width, qty, legs [{symbol, net}], entry_net,
              open_order (dict), risk_usd
      closed: tag, ticker, kind, open_order, close_order, entry_net, exit_net, qty, pnl_usd, closed_day
    """
    filled = [o for o in orders if _f(o.get("filled_qty")) > 0]
    filled.sort(key=lambda o: o.get("filled_at") or o.get("submitted_at") or "")
    open_out, closed_out = [], []
    for tag in sorted(SPREAD_TAGS):
        mine = [o for o in filled if tag_of(o.get("client_order_id")) == tag]
        # pair open and close orders on the same set of contracts
        stack = {}
        for o in mine:
            legs = order_legs(o)
            key = frozenset(l["symbol"] for l in legs)
            opening = all(l["intent"].endswith("_open") for l in legs) if legs else False
            closing = all(l["intent"].endswith("_close") for l in legs) if legs else False
            if opening:
                stack.setdefault(key, []).append(o)
            elif closing and stack.get(key):
                op = stack[key].pop(0)
                qty = _f(o.get("filled_qty")) or 1
                en, ex = net_price(op), net_price(o)
                p = parse_occ(next(iter(key)))
                closed_out.append({"tag": tag, "ticker": p[0] if p else "?", "kind": TAG_KIND.get(tag),
                                   "open_order": op, "close_order": o, "entry_net": en, "exit_net": ex,
                                   "qty": qty, "pnl_usd": round(-(en + ex) * 100 * qty, 2),
                                   "closed_day": (o.get("filled_at") or "")[:10]})
        # open legs = net of everything this tag did
        nets = leg_nets(mine)
        groups = {}
        for sym, q in nets.items():
            p = parse_occ(sym)
            k = (p[0], p[1]) if p else (sym, None)
            groups.setdefault(k, []).append({"symbol": sym, "net": q})
        for (ticker, exp), legs in sorted(groups.items(), key=lambda kv: str(kv[0])):
            kind, width, qty = _describe(legs)
            key = frozenset(l["symbol"] for l in legs)
            opener = (stack.get(key) or [None])[-1]
            entry = net_price(opener) if opener else None
            risk = None
            if entry is not None and kind == "put_credit":
                risk = round((width + entry) * 100 * qty, 2)        # entry is negative (credit)
            elif entry is not None and kind in ("call_debit", "put_debit"):
                risk = round(entry * 100 * qty, 2)
            open_out.append({"tag": tag, "ticker": ticker, "expiration": exp, "kind": kind, "width": width,
                             "qty": qty, "legs": legs, "entry_net": entry, "open_order": opener,
                             "risk_usd": risk})
    return {"open": open_out, "closed": closed_out}


def legs_text(spread):
    """'Dec 18 2026 715/710 puts' style label."""
    parsed = [parse_occ(l["symbol"]) for l in spread["legs"]]
    if not parsed or any(p is None for p in parsed):
        return ",".join(l["symbol"] for l in spread["legs"])
    ps = sorted(parsed, key=lambda p: -p[3])
    exp = ps[0][1]
    strikes = "/".join(f"{p[3]:g}" for p in ps)
    return f"{exp:%b %d %Y} {strikes} {ps[0][2]}s"
