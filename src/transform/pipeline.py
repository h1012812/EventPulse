import time
from pathlib import Path

from src.storage.stage_all import read_all_sources
from src.storage.parquet_io import save_parquet

from src.transform.standardize import (
    standardize_dataframe,
    validate_columns,
    validate_data_types
)

from src.security.mask_pii import mask_pii  # Import PII masking helper for Phase 4
from src.security.pii_scan import run_pii_scan  # Import final PII leak scanner for Phase 4
from src.transform.clean import clean_data
from src.transform.enrich import enrich_data
from src.transform.quality_report import generate_quality_report


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"


# Expected columns for all 9 tables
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
    ],
    "events": [
        "event_id", "event_name", "category_id",
        "category_name", "organizer_id", "city",
        "event_date", "price"
    ],
    "categories": [
        "category_id", "category_name"
    ],
    "clickstream": [
        "click_id", "session_id", "customer_id",
        "event_id", "action", "ts", "device",
        "ip_address", "userid"
    ],
    "checkins": [
        "scan_id", "ticket_id", "event_id",
        "gate", "scan_ts", "scan_status"
    ]
}


# Expected important data types
EXPECTED_TYPES = {
    "customers": {
        "customer_id": "object",
        "signup_date": "datetime"
    },
    "organizers": {
        "organizer_id": "object"
    },
    "orders": {
        "order_id": "object",
        "order_ts": "datetime",
        "total_amount": "float64"
    },
    "order_items": {
        "ticket_id": "object",
        "price": "float64"
    },
    "payments": {
        "payment_id": "object",
        "amount": "float64"
    },
    "events": {
        "event_id": "object",
        "event_date": "datetime",
        "price": "float64"
    },
    "categories": {
        "category_id": "object"
    },
    "clickstream": {
        "click_id": "object",
        "ts": "datetime"
    },
    "checkins": {
        "scan_id": "object",
        "scan_ts": "datetime"
    }
}


# Date columns for each table
DATE_COLUMNS = {
    "customers": ["signup_date"],
    "orders": ["order_ts"],
    "events": ["event_date"],
    "clickstream": ["ts"],
    "checkins": ["scan_ts"]
}


# Price columns for each table
PRICE_COLUMNS = {
    "orders": ["total_amount"],
    "order_items": ["price"],
    "payments": ["amount"],
    "events": ["price"]
}


def run_step(step_name, function):

    print("\n" + "=" * 55)
    print(f"Starting: {step_name}")

    start_time = time.time()

    result = function()

    duration = time.time() - start_time

    print(f"Completed: {step_name}")
    print(f"Time taken: {duration:.2f} seconds")

    return result


# Step 1: Read all sources
def ingestion_step():

    return read_all_sources()


# Step 2: Standardization and validation
def standardization_step(raw_data):

    standardized_data = {}

    for table_name, df in raw_data.items():

        print(f"\nStandardizing: {table_name}")

        standardized_df = standardize_dataframe(
            df,
            date_columns=DATE_COLUMNS.get(table_name),
            price_columns=PRICE_COLUMNS.get(table_name)
        )

        if table_name not in EXPECTED_COLUMNS:
            raise ValueError(
                f"Unexpected table: {table_name}"
            )

        validate_columns(
            standardized_df,
            EXPECTED_COLUMNS[table_name]
        )

        validate_data_types(
            standardized_df,
            EXPECTED_TYPES[table_name]
        )

        print(f"Columns and data types validated: {table_name}")

        standardized_data[table_name] = standardized_df

    return standardized_data


# Step 2b: Apply PII masking right after standardization
def masking_step(standardized_data):

    masked_data = {}

    # Mask sensitive fields across all standardized tables
    for table_name, df in standardized_data.items():
        masked_data[table_name] = mask_pii(df)

    print("PII masking applied to standardized tables.")
    return masked_data


# Step 3: Data cleaning
def cleaning_step(prepared_data):

    return clean_data(prepared_data)


# Step 4: Data enrichment and joins
def enrichment_step(cleaned_data):

    return enrich_data(cleaned_data)


# Step 5: Data quality report
def quality_step(raw_data, cleaned_data):

    return generate_quality_report(
        raw_data,
        cleaned_data
    )


# Step 6: Save final Parquet files
def storage_step(enriched_data):

    CLEAN_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for table_name, df in enriched_data.items():

        file_path = CLEAN_DIR / f"{table_name}.parquet"

        save_parquet(
            df,
            file_path
        )

    return True


# Step 7: Final PII leak scan on saved clean files
def pii_scan_step():

    # Fail pipeline if any unmasked PII is found in output Parquet files
    return run_pii_scan(CLEAN_DIR)


# Main pipeline
def main():

    print("\n" + "=" * 55)
    print("          EVENTPULSE DATA PIPELINE")
    print("=" * 55)

    total_start = time.time()

    # 1. Ingestion
    raw_data = run_step(
        "Data Ingestion",
        ingestion_step
    )

    # Keep original data for the quality report
    original_data = {
        name: df.copy()
        for name, df in raw_data.items()
    }

    # 2. Standardization and validation
    standardized_data = run_step(
        "Standardization and Validation",
        lambda: standardization_step(raw_data)
    )

    # 2b. Mask PII immediately after standardization
    masked_data = run_step(
        "PII Masking",
        lambda: masking_step(standardized_data)
    )

    # 3. Cleaning
    cleaned_data = run_step(
        "Data Cleaning",
        lambda: cleaning_step(masked_data)
    )

    # 4. Enrichment
    enriched_data = run_step(
        "Data Enrichment and Joining",
        lambda: enrichment_step(cleaned_data)
    )

    # 5. Quality report
    run_step(
        "Data Quality Report",
        lambda: quality_step(original_data, cleaned_data)
    )

    # 6. Parquet storage
    run_step(
        "Final Parquet Storage",
        lambda: storage_step(enriched_data)
    )

    # 7. Final PII leak scan
    run_step(
        "PII Leak Scan",
        pii_scan_step
    )

    total_duration = time.time() - total_start

    print("\n" + "=" * 55)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 55)

    print("\nFinal Summary:")

    for table_name, df in enriched_data.items():
        print(f"{table_name}: {len(df)} rows")

    print(
        f"\nTotal execution time: {total_duration:.2f} seconds"
    )

    print(f"\nClean data saved in: {CLEAN_DIR}")

    return enriched_data


if __name__ == "__main__":
    main()