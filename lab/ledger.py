"""ledger/trades.csv helpers (always through the csv module). One row per trade:
the trader adds the row when a spread opens and fills in the close columns when it closes."""
import csv
import os

from lab.positions import base_id, parse_occ

PATH = "ledger/trades.csv"
COLUMNS = ["opened", "closed", "strategy_tag", "ticker", "structure", "legs", "qty", "entry_price",
           "exit_price", "max_risk_usd", "pnl_usd", "account", "order_ids", "notes"]
STRUCTURE = {"put_credit": "put credit spread", "call_debit": "call debit spread", "put_debit": "put debit spread"}


def read(path=PATH):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _write(rows, path):
    header = COLUMNS
    if os.path.exists(path):
        with open(path, newline="") as f:
            header = next(csv.reader(f), COLUMNS) or COLUMNS
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def price_text(net):
    """-0.12 -> '0.12 credit'; 0.34 -> '0.34 debit'."""
    return f"{abs(net):.2f} {'credit' if net < 0 else 'debit'}"


def fill_text(order, closing=False):
    """'sold 715 at 6.22; bought 710 at 4.10' (or 'closed 715 at 6.28; 710 at 5.94')."""
    parts = []
    for l in sorted(order.get("legs") or [], key=lambda l: -(parse_occ(l["symbol"]) or (0, 0, 0, 0))[3]):
        k = (parse_occ(l["symbol"]) or (0, 0, 0, 0))[3]
        p = float(l.get("filled_avg_price") or 0)
        if closing:
            parts.append(f"{k:g} at {p:.2f}")
        else:
            parts.append(f"{'sold' if l['side'] == 'sell' else 'bought'} {k:g} at {p:.2f}")
    return ("closed " if closing else "") + "; ".join(parts)


def find_open_row(rows, tag, ticker, open_client_id):
    want = base_id(open_client_id)
    for r in rows:
        ids = [base_id(x.strip()) for x in (r.get("order_ids") or "").split("/")]
        if r.get("strategy_tag") == tag and r.get("ticker") == ticker and want in ids:
            return r
    return None


def add_open(row, path=PATH):
    rows = read(path)
    rows.append(row)
    _write(rows, path)


def record_close(tag, ticker, open_client_id, closed, exit_price, pnl_usd, close_ids, legs_note, note,
                 fallback_row, path=PATH):
    """Fill in the close of an existing row; add a full row if the open was never logged."""
    rows = read(path)
    r = find_open_row(rows, tag, ticker, open_client_id)
    if r is None:
        r = dict(fallback_row)
        r["notes"] = (r.get("notes", "") + "; row added at close (open was missing from the ledger)").lstrip("; ")
        rows.append(r)
    r["closed"] = closed
    r["exit_price"] = exit_price
    r["pnl_usd"] = f"{pnl_usd:.2f}".rstrip("0").rstrip(".") if pnl_usd is not None else ""
    r["order_ids"] = " / ".join(x for x in [r.get("order_ids", ""), close_ids] if x)
    r["legs"] = "; ".join(x for x in [r.get("legs", ""), legs_note] if x)
    r["notes"] = "; ".join(x for x in [r.get("notes", ""), note] if x)
    _write(rows, path)
    return r
