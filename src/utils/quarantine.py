import csv
from datetime import datetime, timezone
from pathlib import Path

# Default file path for quarantined event rows
DEFAULT_QUARANTINE_FILE = Path("data/quarantine/quarantined_events.csv")


def quarantine_records(
    records: list[dict[str, object]],
    reason: str,
    output_file: Path = DEFAULT_QUARANTINE_FILE,
) -> int:
    # Nothing to write if the incoming list is empty
    if not records:
        return 0

    # Ensure target quarantine folder exists
    output_file.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    enriched_rows: list[dict[str, object]] = []

    for row in records:
        # Copy row so caller data is not mutated unexpectedly
        quarantined_row = dict(row)
        quarantined_row["quarantine_reason"] = reason
        quarantined_row["quarantined_at"] = timestamp
        enriched_rows.append(quarantined_row)

    file_exists = output_file.exists() and output_file.stat().st_size > 0
    fieldnames = list(enriched_rows[0].keys())

    # Append rows so multiple runs or batches accumulate safely
    with output_file.open(mode="a", newline="", encoding="utf-8") as q_file:
        writer = csv.DictWriter(q_file, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(enriched_rows)

    return len(enriched_rows)


if __name__ == "__main__":
    # Sample test rows mimicking planned anomalies from events.csv
    sample_bad_rows = [
        {"event_id": "E006", "city": "Jeddah", "price": "150 SAR"},
        {"event_id": "E012", "city": "jeddah", "price": "200 SAR"},
    ]
    count = quarantine_records(sample_bad_rows, reason="Non-numeric price format")
    print(f"Quarantined {count} rows to {DEFAULT_QUARANTINE_FILE}")