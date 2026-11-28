
# EventPulse

## Project Overview

EventPulse is a data engineering project that simulates an event ticketing company's data system. It focuses on building a data pipeline to collect, process, clean, protect, and store data for analytical purposes.

## Project Objectives

- Generate realistic sample data.
- Ingest data from different sources.
- Standardize and validate data.
- Protect sensitive information using data masking.
- Store processed data in Parquet format.
- Build a Data Warehouse for analytical queries.

## Technologies Used

- Python
- SQLite
- Pandas
- PyArrow
- Faker
- SQL

## Project Structure

```text
EventPulse/
│
├── data/
│   ├── raw/
│   ├── staging/
│   ├── clean/
│   └── warehouse/
│
├── src/
│   ├── generate/
│   ├── ingest/
│   ├── storage/
│   ├── transform/
│   ├── security/
│   └── warehouse/
│
├── logs/
├── requirements.txt
├── .gitignore
└── README.md
```

## Data Pipeline Workflow

1. **Data Generation:** Generate sample customers, organizers, orders, order items, and payments.
2. **Data Ingestion:** Read data from the SQLite source database.
3. **Data Standardization:** Standardize column names, cities, prices, and dates.
4. **Data Validation:** Validate expected columns and data types.
5. **Privacy Masking:** Remove `full_name`, hash `email` and `phone` using `SHA-256` with a secret salt from `.env`, and mask card numbers and IP addresses when available.
6. **PII Leak Scan:** Scan output Parquet files to ensure no unmasked personal data leaks.
7. **Data Storage:** Save processed data as Parquet files.
8. **Data Warehouse:** Load processed data into SQLite warehouse tables.

## Saudi PDPL Privacy Protection

To protect customer data under Saudi Arabia's Personal Data Protection Law (PDPL) while keeping analytical joins working:

- **Direct Identifier Removal:** `full_name` is removed during privacy masking so personal names are not stored in clean datasets.
- **Salted One-Way Hashing:** `email` and `phone` values are normalized (trimmed and lowercased), combined with a secret salt loaded from `.env` (excluded from Git via `.gitignore`), and hashed with `SHA-256`.
- **Field Masking & Leak Verification:** Payment card numbers show only the last four digits (`**** **** **** XXXX`), IPv4 addresses mask the final octet (`x.x.x.0`), and `pii_scan.py` verifies output Parquet files to block unmasked PII leaks.

## Data Quality Testing
## Storage Format

Every table is stored as Parquet with zstd compression, saved by `src/storage/stage_all.py` into `data/staging/`, with the clickstream split into one folder per day. In our test on the clickstream (56,916 rows), zstd made the file 5× smaller than CSV (0.92 MB vs 4.53 MB), wrote as fast as snappy and 10× faster than gzip, and read just as fast (see `reports/compression_chart.html`).






The generated dataset includes intentional data quality issues:

- 50 missing email values.
- 10 negative ticket prices.
- 50 repeated order-detail groups.

## Data Warehouse

The Data Warehouse includes six tables:

- dim_customer
- dim_event
- dim_date
- fact_ticket_sales
- fact_checkins
- fact_sessions

Some tables depend on data provided by other team members and may remain empty until integration.

## How to Run the Project

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate the source database

```bash
python src/generate/gen_db.py
```

### 3. Run the data pipeline

```bash
python src/transform/pipeline.py
```

### 4. Create Data Warehouse tables

```bash
python src/warehouse/test_warehouse.py
```

### 5. Load data into the Data Warehouse

```bash
python src/warehouse/load.py
```

## Team Contributions

This project is developed collaboratively by three team members:

- **Member 1:** Data pipeline and database.
- **Member 2:** Data logs and cleaning.
- **Member 3:** Events data, analysis, and dashboard.

---

**Project:** EventPulse

**Field:** Data Engineering
