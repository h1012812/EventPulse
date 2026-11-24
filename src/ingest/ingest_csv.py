import csv
from pathlib import Path

RAW_DATA_DIR = Path("data/raw")


def read_csv_rows(file_path: Path) -> list[dict[str, str]]:
    # Ensure the CSV file exists before attempting to read it
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    # Open with UTF-8 encoding and return rows as dictionaries keyed by column name
    with file_path.open(mode="r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        return [dict(row) for row in reader]


def ingest_categories(base_dir: Path = RAW_DATA_DIR) -> list[dict[str, str]]:
    # Read all category records from categories.csv
    return read_csv_rows(base_dir / "categories.csv")


def ingest_events(base_dir: Path = RAW_DATA_DIR) -> list[dict[str, str]]:
    # Read all event records from events.csv
    return read_csv_rows(base_dir / "events.csv")


if __name__ == "__main__":
    # Quick smoke test when running this file directly
    categories_rows = ingest_categories()
    events_rows = ingest_events()
    print(f"Loaded {len(categories_rows)} rows from categories.csv")
    print(f"Loaded {len(events_rows)} rows from events.csv")