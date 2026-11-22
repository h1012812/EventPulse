
import sqlite3
import pandas as pd
from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"


# Read cleaned Parquet files
def load_parquet(table_name):
    file_path = CLEAN_DIR / f"{table_name}.parquet"
    return pd.read_parquet(file_path)


# Convert pandas values to SQLite-compatible values
def safe_value(value):
    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")

    if hasattr(value, "item"):
        return value.item()

    return value


def main():

    print("=" * 50)
    print("       EVENTPULSE DATA WAREHOUSE")
    print("=" * 50)

    # Load cleaned source data
    customers = load_parquet("customers")
    orders = load_parquet("orders")
    order_items = load_parquet("order_items")
    payments = load_parquet("payments")

    print("\nClean Parquet files loaded successfully!")

    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    try:

        # Clear old warehouse data
        cursor.execute("DELETE FROM fact_ticket_sales")
        cursor.execute("DELETE FROM fact_checkins")
        cursor.execute("DELETE FROM fact_sessions")
        cursor.execute("DELETE FROM dim_event")
        cursor.execute("DELETE FROM dim_date")
        cursor.execute("DELETE FROM dim_customer")

        # 1. Load Customer Dimension
        print("\nLoading dim_customer...")

        for _, row in customers.iterrows():

            cursor.execute("""
                INSERT INTO dim_customer (
                    customer_id,
                    email_hash,
                    city,
                    region,
                    signup_date
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                safe_value(row["customer_id"]),
                None,
                safe_value(row["city"]),
                safe_value(row["region"]),
                safe_value(row["signup_date"])
            ))

        # 2. Load Event Dimension
        print("Loading dim_event...")

        event_ids = order_items["event_id"].dropna().astype(str).unique()

        for event_id in event_ids:

            cursor.execute("""
                INSERT INTO dim_event (event_id)
                VALUES (?)
            """, (event_id,))

        # 3. Load Date Dimension
        print("Loading dim_date...")

        orders["order_ts"] = pd.to_datetime(
            orders["order_ts"],
            errors="coerce"
        )

        unique_dates = orders["order_ts"].dropna().dt.date.unique()

        for date_value in unique_dates:

            date_text = date_value.strftime("%Y-%m-%d")
            date_key = int(date_value.strftime("%Y%m%d"))

            cursor.execute("""
                INSERT INTO dim_date (
                    date_key,
                    date,
                    weekday,
                    month
                )
                VALUES (?, ?, ?, ?)
            """, (
                date_key,
                date_text,
                date_value.strftime("%A"),
                date_value.month
            ))

        # Get dimension keys
        customer_keys = dict(cursor.execute("""
            SELECT customer_id, customer_key
            FROM dim_customer
        """).fetchall())

        event_keys = dict(cursor.execute("""
            SELECT event_id, event_key
            FROM dim_event
        """).fetchall())

        date_keys = dict(cursor.execute("""
            SELECT date_key, date_key
            FROM dim_date
        """).fetchall())

        # Merge orders with ticket items
        sales_data = orders.merge(
            order_items,
            on="order_id",
            how="inner"
        )

        # Merge payment methods
        sales_data = sales_data.merge(
            payments[["order_id", "method"]],
            on="order_id",
            how="left"
        )

        # 4. Load Ticket Sales Fact
        print("Loading fact_ticket_sales...")

        loaded_sales = 0

        for _, row in sales_data.iterrows():

            customer_id = row["customer_id"]
            event_id = row["event_id"]

            if pd.isna(row["order_ts"]):
                continue

            date_key = int(row["order_ts"].strftime("%Y%m%d"))

            customer_key = customer_keys.get(customer_id)
            event_key = event_keys.get(event_id)

            if customer_key is None or event_key is None:
                continue

            cursor.execute("""
                INSERT INTO fact_ticket_sales (
                    ticket_id,
                    order_id,
                    date_key,
                    customer_key,
                    event_key,
                    seat_class,
                    price,
                    payment_method
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                safe_value(row["ticket_id"]),
                safe_value(row["order_id"]),
                date_key,
                customer_key,
                event_key,
                safe_value(row["seat_class"]),
                safe_value(row["price"]),
                safe_value(row["method"])
            ))

            loaded_sales += 1

        conn.commit()

        print("\nData Warehouse loaded successfully!")

        # Loading Summary
        print("\nLoading Summary:")

        tables = [
            "dim_customer",
            "dim_event",
            "dim_date",
            "fact_ticket_sales",
            "fact_checkins",
            "fact_sessions"
        ]

        for table in tables:

            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]

            print(f"{table}: {count} rows")

        print(f"\nTicket sales loaded: {loaded_sales}")
        print("\nPROCESS COMPLETED SUCCESSFULLY!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
