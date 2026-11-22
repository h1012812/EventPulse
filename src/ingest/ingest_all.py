
from ingest_db import ingest_database


def main():
    print("Starting EventPulse data ingestion...\n")

    # 1. Read SQLite database
    print("Reading SQLite database:")

    database_data = ingest_database()

    print("\nDatabase ingestion completed!")

    # Other sources will be connected later
    # after teammates finish their ingestion scripts.

    print("\nEventPulse ingestion summary:")

    for table, df in database_data.items():
        print(f"{table}: {len(df)} rows")

    print("\nIngestion process finished successfully!")

    return database_data


if __name__ == "__main__":
    main()
