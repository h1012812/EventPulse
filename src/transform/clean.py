
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
QUARANTINE_DIR = PROJECT_ROOT / "data" / "quarantine"


CITY_REGION = {
    "Jeddah": "Makkah",
    "Makkah": "Makkah",
    "Taif": "Makkah",
    "Abha": "Asir",
    "Khamis Mushait": "Asir",
    "Dammam": "Eastern Province",
    "Khobar": "Eastern Province",
    "Dhahran": "Eastern Province",
    "Riyadh": "Riyadh",
    "Madinah": "Madinah",
    "Tabuk": "Tabuk",
    "Hail": "Hail",
    "Jazan": "Jazan",
    "Najran": "Najran",
    "Buraidah": "Qassim",
    "Unaizah": "Qassim"
}


def save_quarantine(df, table_name, reason):
    if df.empty:
        return

    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

    rejected = df.copy()
    rejected["quarantine_reason"] = reason

    path = QUARANTINE_DIR / f"{table_name}_quarantine.parquet"

    if path.exists():
        old = pd.read_parquet(path)
        rejected = pd.concat([old, rejected], ignore_index=True)

    for column in rejected.select_dtypes(include=["object"]).columns:
        rejected[column] = rejected[column].astype("string")

    rejected.to_parquet(path, index=False)


# Merge customer_id and userid in clickstream
def merge_clickstream_customer_ids(tables):

    if "clickstream" not in tables:
        return tables

    df = tables["clickstream"].copy()

    if "customer_id" in df.columns and "userid" in df.columns:

        df["customer_id"] = (
            df["customer_id"]
            .astype("string")
            .str.strip()
        )

        df["userid"] = (
            df["userid"]
            .astype("string")
            .str.strip()
        )

        df["customer_id"] = df["customer_id"].fillna(
            df["userid"]
        )

        df = df.drop(columns=["userid"])

        print(
            "\nMerged clickstream userid into customer_id."
        )

        print(
            "Missing customer IDs after merge:",
            df["customer_id"].isna().sum()
        )

    tables["clickstream"] = df

    return tables


def handle_missing_values(tables):

    rules = {
        "customers": {
            "customer_id": "remove",
            "email": "flag",
            "phone": "flag",
            "city": "flag"
        },
        "organizers": {
            "organizer_id": "remove",
            "name": "remove",
            "city": "flag"
        },
        "orders": {
            "order_id": "remove",
            "customer_id": "remove",
            "order_ts": "remove",
            "status": "flag"
        },
        "order_items": {
            "order_id": "remove",
            "ticket_id": "remove",
            "event_id": "remove",
            "price": "remove"
        },
        "payments": {
            "payment_id": "remove",
            "order_id": "remove",
            "amount": "remove"
        },
        "events": {
            "event_id": "remove",
            "event_name": "remove",
            "city": "flag"
        },
        "categories": {
            "category_id": "remove",
            "category_name": "remove"
        },
        "checkins": {
            "scan_id": "remove",
            "ticket_id": "remove",
            "event_id": "remove",
            "scan_ts": "remove"
        },
        "clickstream": {
            "click_id": "remove",
            "session_id": "remove",
            "customer_id": "flag",
            "event_id": "flag",
            "action": "remove",
            "ts": "remove"
        }
    }

    for table_name, df in tables.items():

        df = df.copy()

        for column, rule in rules.get(table_name, {}).items():

            if column not in df.columns:
                continue

            missing = (
                df[column].isna()
                | df[column].astype("string").str.strip().eq("").fillna(False)
            )

            if rule == "remove":

                save_quarantine(
                    df[missing],
                    table_name,
                    f"Missing required {column}"
                )

                df = df[~missing].copy()

            elif rule == "flag":

                df[f"{column}_missing"] = missing

        tables[table_name] = df

    return tables


def remove_duplicates(tables):

    duplicate_rules = {
        "orders": ["order_id"],
        "checkins": [
            "ticket_id",
            "event_id",
            "gate",
            "scan_ts",
            "scan_status"
        ]
    }

    for table_name, columns in duplicate_rules.items():

        if table_name not in tables:
            continue

        df = tables[table_name].copy()

        if not all(column in df.columns for column in columns):
            continue

        duplicate_mask = df.duplicated(
            subset=columns,
            keep="first"
        )

        save_quarantine(
            df[duplicate_mask],
            table_name,
            "Duplicate record"
        )

        tables[table_name] = df[~duplicate_mask].copy()

    return tables


def quarantine_bad_prices(tables):

    price_columns = {
        "orders": ["total_amount"],
        "order_items": ["price"],
        "payments": ["amount"],
        "events": ["price"]
    }

    for table_name, columns in price_columns.items():

        if table_name not in tables:
            continue

        df = tables[table_name].copy()

        for column in columns:

            if column not in df.columns:
                continue

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

            invalid = df[column] < 0

            save_quarantine(
                df[invalid],
                table_name,
                f"Negative price in {column}"
            )

            df = df[~invalid].copy()

        tables[table_name] = df

    return tables


def quarantine_nonexistent_events(tables):

    if "events" not in tables:
        return tables

    valid_events = set(
        tables["events"]["event_id"].dropna()
    )

    for table_name in ("order_items", "clickstream", "checkins"):

        if table_name not in tables:
            continue

        df = tables[table_name].copy()

        if "event_id" not in df.columns:
            continue

        invalid = (
            df["event_id"].notna()
            & ~df["event_id"].isin(valid_events)
        )

        save_quarantine(
            df[invalid],
            table_name,
            "Event does not exist"
        )

        tables[table_name] = df[~invalid].copy()

    return tables


def quarantine_checkins_before_purchase(tables):

    required = {"orders", "order_items", "checkins"}

    if not required.issubset(tables):
        return tables

    orders = tables["orders"]
    items = tables["order_items"]
    checkins = tables["checkins"]

    order_times = orders[
        ["order_id", "order_ts"]
    ].copy()

    order_times["order_ts"] = pd.to_datetime(
        order_times["order_ts"],
        errors="coerce"
    )

    ticket_orders = items.merge(
        order_times,
        on="order_id",
        how="left"
    )

    ticket_orders = ticket_orders[
        ["ticket_id", "order_ts"]
    ]

    checkins = checkins.merge(
        ticket_orders,
        on="ticket_id",
        how="left"
    )

    checkins["scan_ts"] = pd.to_datetime(
        checkins["scan_ts"],
        errors="coerce"
    )

    invalid = (
        checkins["order_ts"].notna()
        & checkins["scan_ts"].notna()
        & (checkins["scan_ts"] < checkins["order_ts"])
    )

    save_quarantine(
        checkins[invalid],
        "checkins",
        "Check-in before purchase"
    )

    checkins = checkins[~invalid].copy()
    checkins = checkins.drop(columns=["order_ts"])

    tables["checkins"] = checkins

    return tables


def standardize_cities_and_regions(tables):

    for table_name in ("customers", "organizers", "events"):

        if table_name not in tables:
            continue

        df = tables[table_name].copy()

        if "city" not in df.columns:
            continue

        df["city"] = (
            df["city"]
            .astype("string")
            .str.strip()
            .str.title()
        )

        if table_name in ("customers", "events"):

            df["region"] = (
                df["city"]
                .map(CITY_REGION)
                .fillna("Unknown")
            )

        tables[table_name] = df

    return tables


def clean_data(tables):

    print("\nStarting data cleaning...")

    # Clear old quarantine files
    if QUARANTINE_DIR.exists():

        for file in QUARANTINE_DIR.glob("*_quarantine.parquet"):
            file.unlink()

    QUARANTINE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Merge customer IDs before missing-value handling
    tables = merge_clickstream_customer_ids(tables)

    tables = handle_missing_values(tables)
    tables = remove_duplicates(tables)
    tables = quarantine_bad_prices(tables)
    tables = quarantine_nonexistent_events(tables)
    tables = quarantine_checkins_before_purchase(tables)
    tables = standardize_cities_and_regions(tables)

    print("\nData cleaning completed!")

    for table_name, df in tables.items():
        print(f"{table_name}: {len(df)} rows")

    return tables


if __name__ == "__main__":
    print("clean.py is ready.")
