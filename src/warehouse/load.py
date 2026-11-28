
import sqlite3
import pandas as pd
import ast
from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"


# Read Parquet files
def load_parquet(table_name):
    file_path = CLEAN_DIR / f"{table_name}.parquet"

    if not file_path.exists():
        raise FileNotFoundError(f"Missing Parquet file: {file_path}")

    return pd.read_parquet(file_path)


# Convert pandas values to SQLite-compatible values
def safe_value(value):
    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    if hasattr(value, "item"):
        return value.item()

    return value


def normalize_id(value):
    if value is None or pd.isna(value):
        return None

    return str(value).strip()


def get_date_key(value):
    date_value = pd.to_datetime(value, errors="coerce")

    if pd.isna(date_value):
        return None

    return int(date_value.strftime("%Y%m%d"))


def parse_event_ids(value):
    if value is None:
        return []

    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return [value] if value.strip() else []

    # Parquet gives list columns back as numpy arrays
    if hasattr(value, "tolist"):
        value = value.tolist()

    if not isinstance(value, (list, tuple, set)):
        return []

    return [
        str(item).strip()
        for item in value
        if item is not None and not pd.isna(item)
    ]


def create_date_dimension(cursor, dataframes):
    print("\nLoading dim_date...")

    all_dates = set()

    date_columns = [
        ("orders", "order_ts"),
        ("events", "event_date"),
        ("checkins", "scan_ts"),
        ("visit_summary", "visit_start")
    ]

    for df_name, column in date_columns:
        df = dataframes[df_name]

        dates = pd.to_datetime(
            df[column],
            errors="coerce"
        ).dropna()

        for date_value in dates:
            all_dates.add(date_value.strftime("%Y%m%d"))

    date_rows = []

    for date_text in sorted(all_dates):
        date_value = pd.to_datetime(date_text, format="%Y%m%d")

        date_rows.append((
            int(date_text),
            date_value.strftime("%Y-%m-%d"),
            date_value.strftime("%A"),
            date_value.month
        ))

    cursor.executemany("""
        INSERT INTO dim_date (
            date_key,
            date,
            weekday,
            month
        )
        VALUES (?, ?, ?, ?)
    """, date_rows)

    print(f"dim_date: {len(date_rows)} rows")


def main():

    print("=" * 55)
    print("             EVENTPULSE DATA WAREHOUSE")
    print("=" * 55)

    # Load all required clean datasets
    data = {
        "customers": load_parquet("customers"),
        "orders": load_parquet("orders"),
        "order_items": load_parquet("order_items"),
        "payments": load_parquet("payments"),
        "events": load_parquet("events"),
        "checkins": load_parquet("checkins"),
        "visit_summary": load_parquet("visit_summary")
    }

    customers = data["customers"]
    orders = data["orders"].copy()
    order_items = data["order_items"]
    payments = data["payments"]
    events = data["events"]
    checkins = data["checkins"]
    visits = data["visit_summary"]

    print("\nAll clean Parquet files loaded successfully!")

    DB_FILE.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    try:

        # Verify that warehouse tables already exist
        required_tables = {
            "dim_customer",
            "dim_event",
            "dim_date",
            "fact_ticket_sales",
            "fact_checkins",
            "fact_sessions"
        }

        existing_tables = {
            row[0] for row in cursor.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()
        }

        missing_tables = required_tables - existing_tables

        if missing_tables:
            raise RuntimeError(
                "Warehouse tables are missing: "
                + ", ".join(sorted(missing_tables))
                + ". Run create_tables.sql first."
            )

        # Clear previous data in dependency order
        print("\nClearing previous warehouse data...")

        for table in [
            "fact_ticket_sales",
            "fact_checkins",
            "fact_sessions",
            "dim_event",
            "dim_date",
            "dim_customer"
        ]:
            cursor.execute(f"DELETE FROM {table}")

        # 1. Customer Dimension
        print("\nLoading dim_customer...")

        customer_rows = []

        for _, row in customers.iterrows():
            customer_rows.append((
                safe_value(row["customer_id"]),
                safe_value(row.get("email")),  # already hashed in Phase 4
                safe_value(row["city"]),
                safe_value(row["region"]),
                safe_value(row["signup_date"])
            ))

        cursor.executemany("""
            INSERT INTO dim_customer (
                customer_id,
                email_hash,
                city,
                region,
                signup_date
            )
            VALUES (?, ?, ?, ?, ?)
        """, customer_rows)

        print(f"dim_customer: {len(customer_rows)} rows")

        # 2. Event Dimension
        print("\nLoading dim_event...")

        event_rows = []

        for _, row in events.iterrows():
            event_rows.append((
                safe_value(row["event_id"]),
                safe_value(row["event_name"]),
                safe_value(row["category_name"]),
                safe_value(row["organizer_id"]),
                None,
                safe_value(row["city"]),
                safe_value(row["region"]),
                None,
                safe_value(row["event_date"])
            ))

        cursor.executemany("""
            INSERT INTO dim_event (
                event_id,
                title,
                category,
                organizer,
                venue,
                city,
                region,
                capacity,
                start_ts
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, event_rows)

        print(f"dim_event: {len(event_rows)} rows")

        # 3. Date Dimension
        create_date_dimension(cursor, data)

        # Get dimension keys
        customer_keys = {
            str(customer_id): customer_key
            for customer_id, customer_key in cursor.execute("""
                SELECT customer_id, customer_key
                FROM dim_customer
            """).fetchall()
        }

        event_keys = {
            str(event_id): event_key
            for event_id, event_key in cursor.execute("""
                SELECT event_id, event_key
                FROM dim_event
            """).fetchall()
        }

        # 4. Ticket Sales Fact
        print("\nLoading fact_ticket_sales...")

        orders["status"] = (
            orders["status"]
            .astype("string")
            .str.strip()
            .str.lower()
        )

        # Only paid orders count as sales
        paid_orders = orders[
            orders["status"] == "paid"
        ].copy()

        paid_orders["order_ts"] = pd.to_datetime(
            paid_orders["order_ts"],
            errors="coerce"
        )

        # Join paid orders with their ticket items
        sales_data = paid_orders.merge(
            order_items,
            on="order_id",
            how="inner"
        )

        # Avoid duplicate rows if an order has multiple payment records
        payment_data = payments[
            ["order_id", "method"]
        ].drop_duplicates(
            subset=["order_id"],
            keep="first"
        )

        sales_data = sales_data.merge(
            payment_data,
            on="order_id",
            how="left"
        )

        sales_rows = []

        for _, row in sales_data.iterrows():

            customer_key = customer_keys.get(
                normalize_id(row["customer_id"])
            )

            event_key = event_keys.get(
                normalize_id(row["event_id"])
            )

            date_key = get_date_key(row["order_ts"])

            if (
                customer_key is None
                or event_key is None
                or date_key is None
            ):
                continue

            sales_rows.append((
                safe_value(row["ticket_id"]),
                safe_value(row["order_id"]),
                date_key,
                customer_key,
                event_key,
                safe_value(row["seat_class"]),
                safe_value(row["price"]),
                safe_value(row["method"])
            ))

        cursor.executemany("""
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
        """, sales_rows)

        print(f"fact_ticket_sales: {len(sales_rows)} rows")

        # 5. Check-ins Fact
        print("\nLoading fact_checkins...")

        valid_checkins = checkins[
            checkins["scan_status"]
            .astype("string")
            .str.strip()
            .str.lower()
            .eq("valid")
        ].copy()

        checkin_rows = []

        for _, row in valid_checkins.iterrows():

            event_key = event_keys.get(
                normalize_id(row["event_id"])
            )

            date_key = get_date_key(row["scan_ts"])

            if event_key is None or date_key is None:
                continue

            checkin_rows.append((
                safe_value(row["ticket_id"]),
                event_key,
                date_key,
                safe_value(row["scan_ts"]),
                safe_value(row["gate"])
            ))

        cursor.executemany("""
            INSERT INTO fact_checkins (
                ticket_id,
                event_key,
                date_key,
                scan_ts,
                gate
            )
            VALUES (?, ?, ?, ?, ?)
        """, checkin_rows)

        print(f"fact_checkins: {len(checkin_rows)} rows")

        # 6. Sessions Fact
        print("\nLoading fact_sessions...")

        # Build paid purchases by customer and event
        paid_order_items = paid_orders.merge(
            order_items[["order_id", "event_id"]],
            on="order_id",
            how="inner"
        )

        purchases_by_customer = {}

        for _, row in paid_order_items.iterrows():

            customer_id = normalize_id(row["customer_id"])
            event_id = normalize_id(row["event_id"])
            order_ts = pd.to_datetime(
                row["order_ts"],
                errors="coerce"
            )

            if (
                customer_id is None
                or event_id is None
                or pd.isna(order_ts)
            ):
                continue

            purchases_by_customer.setdefault(
                customer_id, []
            ).append((event_id, order_ts))

        session_rows = []

        for _, row in visits.iterrows():

            customer_id = normalize_id(row["customer_id"])

            customer_key = customer_keys.get(customer_id)

            date_key = get_date_key(row["visit_start"])

            if customer_key is None or date_key is None:
                continue

            viewed = int(
                pd.to_numeric(
                    row["view_count"],
                    errors="coerce"
                ) > 0
            )

            # Funnel steps between viewing and buying
            added_to_cart = int(
                pd.to_numeric(row["cart_count"], errors="coerce") > 0
            )
            reached_checkout = int(
                pd.to_numeric(row["checkout_count"], errors="coerce") > 0
            )

            # A purchase is counted only when a paid order
            # matches the customer, checked-out event, and session time.
            checkout_event_ids = set(
                parse_event_ids(row["checkout_events"])
            )

            visit_start = pd.to_datetime(
                row["visit_start"],
                errors="coerce"
            )

            visit_end = pd.to_datetime(
                row["visit_end"],
                errors="coerce"
            )

            purchased = 0

            if (
                checkout_event_ids
                and pd.notna(visit_start)
                and pd.notna(visit_end)
            ):
                for event_id, order_ts in purchases_by_customer.get(
                    customer_id, []
                ):
                    if (
                        event_id in checkout_event_ids
                        and visit_start <= order_ts <= visit_end
                    ):
                        purchased = 1
                        break

            session_rows.append((
                safe_value(row["session_id"]),
                customer_key,
                date_key,
                viewed,
                added_to_cart,
                reached_checkout,
                purchased
            ))

        cursor.executemany("""
            INSERT INTO fact_sessions (
                session_id,
                customer_key,
                date_key,
                viewed,
                added_to_cart,
                reached_checkout,
                purchased
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, session_rows)

        print(f"fact_sessions: {len(session_rows)} rows")

        # Verify foreign key integrity
        foreign_key_errors = cursor.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign key errors detected: {foreign_key_errors[:5]}"
            )

        conn.commit()

        # Final summary
        print("\n" + "=" * 55)
        print("WAREHOUSE LOADING SUMMARY")
        print("=" * 55)

        tables = [
            "dim_customer",
            "dim_event",
            "dim_date",
            "fact_ticket_sales",
            "fact_checkins",
            "fact_sessions"
        ]

        for table in tables:
            count = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count:,} rows")

        print("\nPaid orders:", len(paid_orders))
        print("Valid check-ins:", len(valid_checkins))
        print("\nAll warehouse tables loaded successfully!")
        print("PROCESS COMPLETED SUCCESSFULLY!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
