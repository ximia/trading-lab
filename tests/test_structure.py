"""Offline check for lab/structure.py (E's evening market-structure table)."""
import numpy as np
import pandas as pd


def test_structure_report_works_on_repo_daily_files_without_symbol_column(tmp_path):
    from lab.structure import report
    days = pd.bdate_range("2026-01-01", periods=260)
    close = np.linspace(100, 120, len(days))
    df = pd.DataFrame({"open": close, "high": close + 1, "low": close - 1, "close": close, "volume": 1000,
                       "adjclose": close, "ts": [f"{d.date()} 09:30:00-05:00" for d in days]})
    p = tmp_path / "qqq_daily.csv"
    df.to_csv(p, index=False)
    s, text = report(str(p))
    assert s["ticker"] == "QQQ" and text.startswith("## QQQ")
