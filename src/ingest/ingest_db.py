import sqlite3
import pandas as pd
from pathlib import Path

# Get project directory
ROOT = Path(__file__).resolve().parents[2]

# Database path
DB_PATH = ROOT / "data" / "raw" / "source_db.sqlite"


def ingest_database():
    """Read all database tables into Pandas DataFrames."""

    conn = sqlite3.connect(DB_PATH)

    tables = [
        "customers",
        "organizers",
        "orders",
        "order_items",
        "payments"
    ]

    dataframes = {}

    for table in tables:
        df = pd.read_sql_query(
            f"SELECT * FROM {table}",
            conn
        )

        dataframes[table] = df

        print(f"{table}: {len(df)} rows loaded")

    conn.close()

    return dataframes


if __name__ == "__main__":
    data = ingest_database()
    print("\nAll database tables loaded successfully!")