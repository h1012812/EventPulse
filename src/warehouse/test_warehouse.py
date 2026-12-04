
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"

EXPECTED_TABLES = {
    "dim_customer",
    "dim_date",
    "dim_event",
    "fact_checkins",
    "fact_sessions",
    "fact_ticket_sales",
}


def test_warehouse():
    if not DB_FILE.exists():
        raise FileNotFoundError(f"Database not found: {DB_FILE}")

    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()

        actual_tables = {
            row[0]
            for row in cursor.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
            """).fetchall()
        }

        missing_tables = EXPECTED_TABLES - actual_tables

        assert not missing_tables, (
            f"Missing warehouse tables: {missing_tables}"
        )

        print("All expected tables exist.")

        # Verify that all warehouse tables contain data
        for table in sorted(EXPECTED_TABLES):
            count = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count > 0, f"{table} is empty!"

            print(f"{table}: {count:,} rows")

        # Check database integrity
        integrity = cursor.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert integrity == "ok", (
            f"Database integrity check failed: {integrity}"
        )

        # Check foreign key integrity
        foreign_key_errors = cursor.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        assert not foreign_key_errors, (
            f"Foreign key errors: {foreign_key_errors[:5]}"
        )

    print("\nDatabase integrity: OK")
    print("Foreign key integrity: OK")
    print("WAREHOUSE TEST PASSED!")


if __name__ == "__main__":
    test_warehouse()
