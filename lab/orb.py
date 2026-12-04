"""First-hour opening range breakout (ORB) on SPY: live state for today.

Rules (best version from round 1, a weak pass; paper trade only):
  RANGE   high and low of the first hour (9:30-10:30 ET = 6:30-7:30 AM PT)
  ENTRY   the first later HOURLY bar that CLOSES above the range high (long) or below the
          range low (short); enter at that close. No entries after the 2:30-3:30 PM ET bar.
  STOP    the middle of the range
  TARGET  entry + 2 x (entry - stop) for longs (mirror for shorts)
  EXIT    stop, target, or the close (3:59 PM ET = 12:59 PM PT), whichever comes first
  One trade per day.

  python -m lab.orb state --csv today_spy_1h.csv
      CSV = today's hourly bars so far (from lab.data). Bars still forming are ignored:
      pass only completed bars, or use --now "2026-12-07 10:31" (ET) to drop unfinished ones.
"""
import argparse
import json

import pandas as pd

from lab.data import load_csv


def state(csv, now=None):
    h = load_csv(csv)
    today = h.day.max()
    bars = h[h.day == today].sort_values("ts").reset_index(drop=True)
    if now:
        now = pd.Timestamp(now).tz_localize("America/New_York") if pd.Timestamp(now).tzinfo is None else pd.Timestamp(now)
        bars = bars[bars.ts + pd.Timedelta(hours=1) <= now].reset_index(drop=True)
    return state_from_bars(bars, str(today))


def state_from_bars(bars, day):
    """Same rules on today's COMPLETED hourly bars (ts in New York time, first bar 09:30)."""
    bars = bars.sort_values("ts").reset_index(drop=True)
    out = {"day": str(day), "completed_bars": len(bars)}
    if len(bars) == 0 or bars.ts.iloc[0].strftime("%H:%M") != "09:30":
        out["status"] = "first hour not complete yet"
        return out
    orh, orl = float(bars.high.iloc[0]), float(bars.low.iloc[0])
    mid = (orh + orl) / 2
    out.update(range_high=round(orh, 2), range_low=round(orl, 2), stop_level_middle=round(mid, 2))
    for k in range(1, len(bars)):
        b = bars.iloc[k]
        if b.ts.hour * 60 + b.ts.minute > 14 * 60 + 30:
            break
        side = "long" if b.close > orh else "short" if b.close < orl else None
        if side:
            entry = float(b.close)
            risk = abs(entry - mid)
            target = entry + 2 * risk if side == "long" else entry - 2 * risk
            out.update(status="breakout", side=side, signal_bar=b.ts.strftime("%H:%M ET"),
                       entry=round(entry, 2), stop=round(mid, 2), target=round(target, 2),
                       signal_is_latest_bar=bool(k == len(bars) - 1))
            return out
    out["status"] = "no breakout yet" if len(bars) < 7 else "no breakout today"
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("state")
    s.add_argument("--csv", required=True)
    s.add_argument("--now")
    a = ap.parse_args()
    print(json.dumps(state(a.csv, a.now), indent=2))
