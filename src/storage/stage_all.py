"""
stage_all.py  (Phase 2 – store it efficiently)

Reads every raw source and saves each table as Parquet in data/staging/.
Nothing is cleaned here: staging is the raw data, just in a faster format.
Cleaning happens in Phase 3 and goes to data/clean/ (this script creates that folder too).

Sources -> staging files:
  source_db.sqlite  -> customers, organizers, orders, order_items, payments (.parquet)
  events.csv        -> events.parquet
  categories.csv    -> categories.parquet
  checkins.jsonl    -> checkins.parquet
  clickstream.jsonl -> clickstream/  (one folder per day: clickstream/date=2025-01-01/...)

Run from the repo root, after the Phase 1 generators:
    python src/storage/stage_all.py
"""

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

log = get_logger("staging", PROJECT_ROOT / "logs" / "pipeline.log")


def folder_size_kb(path):
    """Size of a file, or of every file inside a folder, in KB."""
    path = Path(path)
    if path.is_file():
        return path.stat().st_size / 1024
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1024


def read_all_sources():
    """Read every raw source into {table_name: DataFrame}."""
    tables = {}

    tables.update(ingest_database())

    tables["events"] = pd.DataFrame(ingest_events(RAW_DIR))
    tables["categories"] = pd.DataFrame(ingest_categories(RAW_DIR))
    print(f"events: {len(tables['events'])} rows loaded")
    print(f"categories: {len(tables['categories'])} rows loaded")

    tables.update(ingest_json())
    return tables


def add_day_column(clickstream):
    """Add a 'date' column (YYYY-MM-DD) from the click time, used to split by day."""
    ts = pd.to_datetime(clickstream["ts"], errors="coerce")
    clickstream = clickstream.copy()
    clickstream["date"] = ts.dt.strftime("%Y-%m-%d").fillna("unknown")
    return clickstream


def main():
    start = time.time()
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    print("Reading raw sources...\n")
    tables = read_all_sources()

    print("\nSaving to data/staging/ as Parquet...\n")
    summary = []
    for name, df in tables.items():
        if name == "clickstream":
            path = STAGING_DIR / "clickstream"
            save_parquet(add_day_column(df), path, partition_cols=["date"])
        else:
            path = STAGING_DIR / f"{name}.parquet"
            save_parquet(df, path)

        # Check: reading it back gives the same number of rows
        reloaded = load_parquet(path)
        if len(reloaded) != len(df):
            raise ValueError(f"{name}: saved {len(df)} rows but read back {len(reloaded)}")

        summary.append({
            "table": name,
            "rows": len(df),
            "size_kb": round(folder_size_kb(path), 1),
            "path": str(path.relative_to(PROJECT_ROOT)),
        })
        log.info(f"staged {name}: {len(df)} rows -> {path.relative_to(PROJECT_ROOT)}")

    days = len([p for p in (STAGING_DIR / "clickstream").iterdir() if p.is_dir()])

    print("\n" + "=" * 60)
    print("STAGING COMPLETE")
    print("=" * 60)
    print(pd.DataFrame(summary).to_string(index=False))
    print(f"\nclickstream is split into {days} day folders")
    print(f"Total time: {time.time() - start:.1f} seconds")
    log.info(f"staging finished: {len(summary)} tables, clickstream in {days} day folders")


if __name__ == "__main__":
    main()
