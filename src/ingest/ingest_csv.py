
import csv
from pathlib import Path

RAW_DATA_DIR = Path("data/raw")


def read_csv_rows(file_path: Path) -> list[dict[str, str]]:
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    with file_path.open(
        mode="r",
        newline="",
        encoding="utf-8"
    ) as csv_file:
        reader = csv.DictReader(csv_file)
        return [dict(row) for row in reader]


def ingest_categories(base_dir: Path = RAW_DATA_DIR):
    return read_csv_rows(base_dir / "categories.csv")


def ingest_events(base_dir: Path = RAW_DATA_DIR):
    return read_csv_rows(base_dir / "events.csv")


if __name__ == "__main__":
    categories_rows = ingest_categories()
    events_rows = ingest_events()

    print(f"Loaded {len(categories_rows)} rows from categories.csv")
    print(f"Loaded {len(events_rows)} rows from events.csv")
