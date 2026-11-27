
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

for folder in (
    "ingest",
    "storage",
    "security",
    "transform",
    "utils"
):
    sys.path.insert(
        0,
        str(PROJECT_ROOT / "src" / folder)
    )


# Import staging instead of ingest_all
from stage_all import main as stage_data

from standardize import (
    standardize_dataframe,
    validate_columns,
    validate_data_types
)

from mask_pii import mask_pii
from parquet_io import save_parquet


CLEAN_DIR = PROJECT_ROOT / "data" / "clean"


# Expected columns for Database tables
EXPECTED_COLUMNS = {
    "customers": [
        "customer_id", "full_name", "email", "phone",
        "city", "region", "signup_date"
    ],

    "organizers": [
        "organizer_id", "name", "city"
    ],

    "orders": [
        "order_id", "customer_id", "order_ts",
        "status", "total_amount"
    ],

    "order_items": [
        "order_id", "ticket_id", "event_id",
        "seat_class", "price"
    ],

    "payments": [
        "payment_id", "order_id", "method",
        "installments", "amount", "card_number"
    ]
}


# Expected data types
EXPECTED_TYPES = {
    "customers": {
        "customer_id": "object",
        "full_name": "object",
        "email": "object",
        "phone": "object",
        "city": "object",
        "region": "object",
        "signup_date": "datetime"
    },

    "organizers": {
        "organizer_id": "object",
        "name": "object",
        "city": "object"
    },

    "orders": {
        "order_id": "object",
        "customer_id": "object",
        "order_ts": "datetime",
        "status": "object",
        "total_amount": "float64"
    },

    "order_items": {
        "order_id": "object",
        "ticket_id": "object",
        "event_id": "object",
        "seat_class": "object",
        "price": "float64"
    },

    "payments": {
        "payment_id": "object",
        "order_id": "object",
        "method": "object",
        "installments": "int64",
        "amount": "float64",
        "card_number": "object"
    }
}


def run_step(step_name, function):

    print(f"\nStarting: {step_name}")

    start_time = time.time()

    result = function()

    duration = time.time() - start_time

    print(f"Completed: {step_name}")
    print(f"Time taken: {duration:.2f} seconds")

    return result


# Step 1: Data Ingestion and Staging
def ingestion_step():
    return stage_data()


# Step 2: Standardization and Validation
def standardization_step(raw_data):

    cleaned_data = {}

    date_columns = {
        "customers": ["signup_date"],
        "orders": ["order_ts"]
    }

    price_columns = {
        "orders": ["total_amount"],
        "order_items": ["price"],
        "payments": ["amount"]
    }

    for table_name, df in raw_data.items():

        print(f"\nStandardizing: {table_name}")

        cleaned_df = standardize_dataframe(
            df,
            date_columns=date_columns.get(table_name),
            price_columns=price_columns.get(table_name)
        )

        # Validate known Database schemas
        if table_name in EXPECTED_COLUMNS:

            validate_columns(
                cleaned_df,
                EXPECTED_COLUMNS[table_name]
            )

            print(f"Columns validated: {table_name}")

            validate_data_types(
                cleaned_df,
                EXPECTED_TYPES[table_name]
            )

            print(f"Data types validated: {table_name}")

        else:
            print(
                f"General standardization completed: {table_name}"
            )

        cleaned_data[table_name] = cleaned_df

    return cleaned_data


# Step 3: Privacy Masking
def privacy_step(cleaned_data):

    masked_data = {}

    for table_name, df in cleaned_data.items():

        print(f"\nMasking: {table_name}")

        masked_data[table_name] = mask_pii(df)

    return masked_data


# Step 4: Save Cleaned Data
def storage_step(masked_data):

    CLEAN_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for table_name, df in masked_data.items():

        file_path = CLEAN_DIR / f"{table_name}.parquet"

        save_parquet(df, file_path)

        print(f"Saved {table_name} successfully.")

    return True


# Main Pipeline
def main():

    print("=" * 55)
    print("          EVENTPULSE DATA PIPELINE")
    print("=" * 55)

    total_start = time.time()

    # 1. Ingestion and Staging
    raw_data = run_step(
        "Data Ingestion and Staging",
        ingestion_step
    )

    # 2. Standardization and Validation
    cleaned_data = run_step(
        "Data Standardization and Validation",
        lambda: standardization_step(raw_data)
    )

    # 3. Privacy Masking
    masked_data = run_step(
        "PII Masking",
        lambda: privacy_step(cleaned_data)
    )

    # 4. Clean Parquet Storage
    run_step(
        "Clean Parquet Storage",
        lambda: storage_step(masked_data)
    )

    total_duration = time.time() - total_start

    print("\n" + "=" * 55)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 55)

    print("\nFinal Summary:")

    for table_name, df in masked_data.items():
        print(f"{table_name}: {len(df)} rows")

    print(
        f"\nTotal execution time: {total_duration:.2f} seconds"
    )

    return masked_data


if __name__ == "__main__":
    main()
