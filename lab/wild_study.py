"""Quick study for strategy D "Wild" swing parts (Dec 4, 2026).

Same method as round 1: versions built on 2017-2023, checked on unseen 2024-2026, 0.01% cost,
share-move returns (% of the underlying). Tickers SPY, QQQ, IWM, DIA.
  dip  : buy the close when RSI(2) < t (no trend filter), sell 3 trading days later
  fade : short the close when RSI(2) > t AND the close is below its 200-day average,
         cover 3 trading days later

    python -m lab.wild_study
"""
import numpy as np
import pandas as pd

from lab.strategies import COST, load_daily, stats

SPLIT = pd.Timestamp("2024-01-01").date()
TICKERS = ["spy", "qqq", "iwm", "dia"]


def trades(d, kind, t, hold=3):
    out, i, n = [], 0, len(d)
    while i < n - hold:
        r = d.iloc[i]
        if kind == "dip":
            ok = r.rsi2 < t
        else:
            ok = r.rsi2 > t and not np.isnan(r.sma200) and r.aclose < r.sma200
        if not ok:
            i += 1
            continue
        x = d.iloc[i + hold]
        move = x.aclose / r.aclose - 1
        out.append((x.day, (move if kind == "dip" else -move) - COST))
        i += hold + 1
    return out


def main():
    rows = []
    for kind, ts in (("dip", [25, 30, 35]), ("fade", [85, 90, 95])):
        for t in ts:
            for tk in TICKERS:
                d = load_daily(f"data/{tk}_daily.csv")
                tr = trades(d, kind, t)
                a = stats([r for day, r in tr if day < SPLIT])
                b = stats([r for day, r in tr if day >= SPLIT])
                rows.append(dict(part=kind, threshold=t, ticker=tk.upper(),
                                 build_trades=a["trades"], build_pf=round(a["pf"], 2), build_total=round(a["total_pct"], 1),
                                 check_trades=b["trades"], check_win=round(b["win_pct"], 0),
                                 check_pf=round(b["pf"], 2), check_total=round(b["total_pct"], 1),
                                 check_dd=round(b["max_dd_pct"], 1)))
    df = pd.DataFrame(rows)
    df.to_csv("results/wild_d_parts.csv", index=False)
    print(df.to_string(index=False))
    print(f"\nversions tried: {len(df)} (2 parts x 3 thresholds x 4 tickers)")


if __name__ == "__main__":
    main()
