
import sys
import time
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

for folder in ("ingest", "storage", "utils"):
    sys.path.insert(0, str(PROJECT_ROOT / "src" / folder))

from ingest_csv import ingest_categories, ingest_events
from ingest_db import ingest_database
from ingest_json import ingest_json
from logger import get_logger
from parquet_io import load_parquet, save_parquet


RAW_DIR = PROJECT_ROOT / "data" / "raw"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

log = get_logger(
    "staging",
    PROJECT_ROOT / "logs" / "pipeline.log"
)


def folder_size_kb(path):
    path = Path(path)

    if path.is_file():
        return path.stat().st_size / 1024

    return sum(
        f.stat().st_size
        for f in path.rglob("*")
        if f.is_file()
    ) / 1024


def read_all_sources():
    """Read Database, CSV, and JSON sources."""

    tables = {}

    # 1. Database
    print("\nReading Database...")
    tables.update(ingest_database())

    # 2. CSV
    print("\nReading CSV files...")

    tables["events"] = pd.DataFrame(
        ingest_events(RAW_DIR)
    )

    tables["categories"] = pd.DataFrame(
        ingest_categories(RAW_DIR)
    )

    # 3. JSON
    print("\nReading JSON files...")
    tables.update(ingest_json())

    print("\nAll sources loaded:")

    for name, df in tables.items():
        print(f"{name}: {len(df)} rows")

    return tables


def add_day_column(clickstream):
    """Add date column for clickstream partitioning."""

    clickstream = clickstream.copy()

    if "ts" not in clickstream.columns:
        raise ValueError(
            "Clickstream data must contain a 'ts' column."
        )

    ts = pd.to_datetime(
        clickstream["ts"],
        errors="coerce"
    )

    clickstream["date"] = (
        ts.dt.strftime("%Y-%m-%d").fillna("unknown")
    )

    return clickstream


def main():

    start = time.time()

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("EVENTPULSE - DATA STAGING")
    print("=" * 60)

    print("\nReading all raw sources...")

    tables = read_all_sources()

    print("\nSaving data as Parquet...")

    summary = []
    staged_tables = {}

    for name, df in tables.items():

        if name == "clickstream":

            path = STAGING_DIR / "clickstream"

            staged_df = add_day_column(df)

            save_parquet(
                staged_df,
                path,
                partition_cols=["date"]
            )

        else:

            path = STAGING_DIR / f"{name}.parquet"

            staged_df = df.copy()

            save_parquet(staged_df, path)

        # Verify saved data
        reloaded = load_parquet(path)

        if len(reloaded) != len(staged_df):
            raise ValueError(
                f"{name}: saved {len(staged_df)} rows "
                f"but loaded {len(reloaded)} rows"
            )

        staged_tables[name] = staged_df

        summary.append({
            "table": name,
            "rows": len(staged_df),
            "size_kb": round(folder_size_kb(path), 1),
            "path": str(path.relative_to(PROJECT_ROOT))
        })

        log.info(
            f"Staged {name}: {len(staged_df)} rows"
        )

    clickstream_path = STAGING_DIR / "clickstream"

    days = (
        len([
            p for p in clickstream_path.iterdir()
            if p.is_dir()
        ])
        if clickstream_path.exists()
        else 0
    )

    print("\n" + "=" * 60)
    print("STAGING COMPLETE")
    print("=" * 60)

    print(pd.DataFrame(summary).to_string(index=False))

    print(f"\nClickstream day folders: {days}")

    print(
        f"Total time: {time.time() - start:.2f} seconds"
    )

    log.info(
        f"Staging finished: {len(summary)} tables"
    )

    # Return all staged tables to the main pipeline
    return staged_tables


if __name__ == "__main__":
    main()
