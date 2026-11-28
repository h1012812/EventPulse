"""
create_views.py  (Phase 5, Member 2)

Creates (or refreshes) the KPI views from kpi_views.sql inside the warehouse,
then prints each view's row count and the headline numbers.

Run from the repo root, after load.py:
    python src/warehouse/create_views.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_FILE = PROJECT_ROOT / "src" / "warehouse" / "kpi_views.sql"
DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"


def main():
    if not DB_FILE.exists():
        raise FileNotFoundError(f"{DB_FILE} not found. Run load.py first.")

    conn = sqlite3.connect(DB_FILE)
    try:
        conn.executescript(SQL_FILE.read_text(encoding="utf-8"))

        views = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'view' AND name LIKE 'kpi_%' ORDER BY name"
        )]
        print("=" * 50)
        print("KPI VIEWS CREATED")
        print("=" * 50)
        for view in views:
            count = conn.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
            print(f"{view:<24} {count:>6} rows")

        overview = pd.read_sql("SELECT * FROM kpi_overview", conn).iloc[0]
        print("\nHeadline numbers:")
        print(f"  Total revenue:    {overview['total_revenue']:,.0f} SAR")
        print(f"  Tickets sold:     {int(overview['tickets_sold']):,}")
        print(f"  Conversion rate:  {overview['conversion_rate']:.1%}")
        print(f"  No-show rate:     {overview['no_show_rate']:.1%}")

        print("\nTop categories:")
        print(pd.read_sql("SELECT * FROM kpi_top_categories LIMIT 3", conn).to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
