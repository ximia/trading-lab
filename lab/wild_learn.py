"""Strategy D "Wild": how it learns from its own results, and its safety stops.

Every day, from D's closed trades in ledger/trades.csv:
  - Scoreboard per part (dip = wdip, breakout = wbo, ibs = wibs): trades, wins, P/L, profit factor.
  - Bench: a part with 15+ closed trades and a profit factor under 0.9 stops opening new trades.
    (Fewer than 15 trades is mostly luck either way, so nothing is benched before that.)
  - Daily stop: if D's closed trades lost more than $250 today, no new D trades until tomorrow.
  - Floor: if D's virtual account ($5,000 + closed P/L) falls under $4,000, D stops opening trades
    until C says go (raise or reset the floor in lab/config.py WILD).
The AI reviews (evening research / weekly review) read runs/wild_scoreboard.md and propose
changes; strategy changes still need C's OK.
"""
import os

from lab import config as C, ledger

PARTS = {"dip": "wdip", "breakout": "wbo", "ibs": "wibs"}


def _pnls(rows, tag):
    out = []
    for r in rows:
        if r.get("strategy_tag") == tag and r.get("closed") and r.get("pnl_usd") not in (None, ""):
            try:
                out.append((r["closed"], float(r["pnl_usd"])))
            except ValueError:
                pass
    return out


def stats(pnls):
    vals = [p for _, p in pnls]
    wins, losses = [p for p in vals if p > 0], [p for p in vals if p <= 0]
    pf = (sum(wins) / -sum(losses)) if sum(losses) < 0 else (float("inf") if wins else None)
    return {"trades": len(vals), "wins": len(wins), "pnl": round(sum(vals), 2), "pf": pf,
            "avg": round(sum(vals) / len(vals), 2) if vals else 0.0}


def status(today, rows=None):
    """{"value", "today_pnl", "parts": {part: stats + benched}, "stop": reason or ""}"""
    W = C.WILD
    rows = ledger.read() if rows is None else rows
    parts, all_p = {}, []
    for part, tag in PARTS.items():
        p = _pnls(rows, tag)
        all_p += p
        s = stats(p)
        s["benched"] = bool(s["trades"] >= W["bench_min_trades"] and s["pf"] is not None and s["pf"] < W["bench_pf"])
        parts[part] = s
    value = W["bankroll"] + sum(v for _, v in all_p)
    today_pnl = sum(v for d, v in all_p if d == str(today))
    stop = ""
    if value < W["floor"]:
        stop = f"D's account is ${value:,.0f}, under the ${W['floor']:,} floor: stopped until C says go"
    elif today_pnl < -W["daily_loss_stop"]:
        stop = f"D lost ${-today_pnl:,.0f} today (limit ${W['daily_loss_stop']}): no new trades today"
    return {"value": round(value, 2), "today_pnl": round(today_pnl, 2), "parts": parts, "stop": stop}


def blocked(part, today, rows=None):
    """Reason D's `part` may not open a trade now, or ''."""
    st = status(today, rows)
    if st["stop"]:
        return st["stop"]
    s = st["parts"][part]
    if s["benched"]:
        return f"{part} part benched: profit factor {s['pf']:.2f} over {s['trades']} trades"
    return ""


def scoreboard_md(today, rows=None):
    st = status(today, rows)
    md = [f"# Strategy D (Wild) scoreboard, {today}", "",
          f"Virtual account: ${st['value']:,.2f} (started at ${C.WILD['bankroll']:,}). Closed P/L today: "
          f"${st['today_pnl']:,.2f}.", ""]
    if st["stop"]:
        md += [f"**STOPPED:** {st['stop']}", ""]
    md += ["| Part | Trades | Wins | P/L | Avg trade | Profit factor | Status |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for part, s in st["parts"].items():
        pf = "-" if s["pf"] is None else ("all wins" if s["pf"] == float("inf") else f"{s['pf']:.2f}")
        state = "BENCHED" if s["benched"] else ("learning (<15 trades)" if s["trades"] < C.WILD["bench_min_trades"]
                                                 else "active")
        md.append(f"| {part} | {s['trades']} | {s['wins']} | ${s['pnl']:,.2f} | ${s['avg']:,.2f} | {pf} | {state} |")
    md += ["", "Rules: a part is benched after 15+ trades with profit factor under 0.9; D stops for the day after "
           "losing $250, and stops until C says go under $4,000. Paper trading only."]
    return "\n".join(md) + "\n"


def write_scoreboard(today, repo="."):
    os.makedirs(os.path.join(repo, "runs"), exist_ok=True)
    text = scoreboard_md(today, ledger.read(os.path.join(repo, ledger.PATH)))
    with open(os.path.join(repo, "runs", "wild_scoreboard.md"), "w") as f:
        f.write(text)
    return text
