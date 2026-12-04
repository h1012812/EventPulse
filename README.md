# EventPulse

## Project Overview

EventPulse is an applied Data Engineering project that simulates an event ticketing platform. It focuses on building an end-to-end data pipeline to collect, ingest, standardize, validate, clean, protect, and store data for analytical purposes.

The project also includes a SQLite Data Warehouse, analytical KPI views, and an interactive dashboard for exploring business performance.

## Project Objectives

- Generate realistic synthetic datasets with intentional data quality issues.
- Ingest data from multiple sources.
- Standardize and validate incoming data.
- Clean and enrich datasets.
- Protect sensitive information through PII masking.
- Store processed datasets in compressed Parquet format.
- Build a Data Warehouse using a dimensional model.
- Calculate business KPIs using SQL.
- Visualize analytical results through an interactive dashboard.

## Technologies Used

- Python
- SQLite
- Pandas
- PyArrow
- Faker
- SQL
- Streamlit
- Plotly
- Apache Parquet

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
├── dashboard/
│   └── charts.py
│
├── reports/
│   ├── data_quality_report.csv
│   └── compression_chart.html
│
├── logs/
├── app.py
├── requirements.txt
├── .gitignore
├── .env.example
└── README.md
```

## Data Pipeline Workflow

The EventPulse pipeline consists of the following stages:

1. **Data Generation:** Generate synthetic customers, organizers, orders, order items, and payments.

2. **Data Ingestion:** Read data from SQLite, CSV, and JSONL sources with logging and error handling.

3. **Data Standardization and Validation:** Standardize column names, data formats, and data types, then validate expected columns and schemas.

4. **PII Masking:** Remove direct identifiers and protect sensitive customer information before analytical storage.

5. **Data Cleaning:** Handle missing values, duplicate records, invalid records, and merge customer identifiers across datasets.

6. **Data Enrichment:** Generate customer summaries, visit summaries, enriched orders, and ticket attendance records.

7. **Data Quality Reporting:** Generate a report containing missing values, handled issues, unresolved missing values, and duplicate statistics.

8. **Parquet Storage:** Save cleaned and enriched datasets using Zstandard compression.

9. **PII Leak Scan:** Scan clean Parquet files to verify that unmasked personal information does not leak into analytical storage.

10. **Data Warehouse:** Load processed datasets into SQLite dimension and fact tables.

11. **Analytics and Dashboard:** Create SQL KPI views and visualize business performance using Streamlit and Plotly.

## Saudi PDPL Privacy Protection

EventPulse applies privacy protection techniques inspired by the principles of Saudi Arabia's Personal Data Protection Law (PDPL).

The project implements the following measures:

- **Direct Identifier Removal:** Remove `full_name` from clean analytical datasets.
- **Salted One-Way Hashing:** Normalize email and phone values, combine them with a secret salt loaded from `.env`, and hash them using SHA-256.
- **Payment Card Masking:** Display only the last four digits of payment card numbers when available.
- **IP Address Masking:** Mask the final IPv4 octet when available.
- **PII Leak Verification:** Use `pii_scan.py` to scan output Parquet files for unmasked personal information.

The secret salt is stored in `.env` and excluded from Git through `.gitignore`.

These are technical privacy safeguards and do not, by themselves, establish full legal compliance with PDPL.

## Data Quality Testing

The generated dataset includes intentional data quality issues:

- 50 missing email values.
- 10 negative ticket prices.
- 50 repeated order-detail groups.

The pipeline includes data quality checks to identify and handle these issues.

The data quality report contains:

- Rows before and after cleaning.
- Missing values before and after cleaning.
- Handled missing values.
- Unresolved missing values.
- Duplicate records before and after cleaning.

Additional testing includes:

- Parquet round-trip testing to verify data consistency.
- PII leak scanning.
- Data Warehouse table existence checks.
- Database integrity checks.
- Foreign key integrity checks.

## Storage Format

EventPulse uses Apache Parquet as its analytical storage format.

The processed datasets are saved in Parquet format using Zstandard (zstd) compression.

The project stores intermediate datasets in `data/staging/` and cleaned and enriched datasets in `data/clean/`.

The clickstream dataset contains 56,916 records. In the compression experiment, Zstandard produced a file approximately five times smaller than CSV (0.92 MB compared with 4.53 MB).

The compression comparison is documented in `reports/compression_chart.html`.

## Data Warehouse

The EventPulse Data Warehouse is implemented using SQLite and follows a dimensional modeling approach.

It consists of six tables:

### Dimension Tables

- `dim_customer`
- `dim_event`
- `dim_date`

### Fact Tables

- `fact_ticket_sales`
- `fact_checkins`
- `fact_sessions`

The warehouse supports analytical queries and KPI reporting.

All six tables were successfully populated during project integration.

## Key Performance Indicators (KPIs)

The project includes 10 analytical SQL views:

- `kpi_attendance`
- `kpi_booking_lead_time`
- `kpi_conversion_funnel`
- `kpi_conversion_rate`
- `kpi_daily_revenue`
- `kpi_no_show_rate`
- `kpi_overview`
- `kpi_peak_arrival`
- `kpi_revenue_by_region`
- `kpi_top_categories`

### Project Results

The data pipeline successfully processed and stored the datasets, and the Data Warehouse was populated with the processed data.

Key processing results:

| Dataset | Records |
|---|---:|
| Customers | 5,000 |
| Organizers | 15 |
| Orders | 4,995 |
| Order Items | 10,016 |
| Payments | 4,995 |
| Events | 80 |
| Categories | 8 |
| Clickstream | 56,811 |
| Check-ins | 2,174 |
| Visit Summaries | 19,949 |
| Customer Summaries | 5,000 |
| Enriched Orders | 4,995 |
| Enriched Tickets | 10,016 |

### Headline Business Metrics

| KPI | Result |
|---|---:|
| Total Revenue | 805,750 SAR |
| Tickets Sold | 3,160 |
| Conversion Rate | 0.7% |
| No-show Rate | 15.8% |

The no-show rate is calculated using 2,491 eligible tickets based on the warehouse attendance view's sale-date condition.

### Top-Selling Categories

| Rank | Category | Tickets Sold | Revenue (SAR) |
|---|---|---:|---:|
| 1 | Concerts | 578 | 147,025 |
| 2 | Comedy | 560 | 141,050 |
| 3 | Theater | 551 | 138,150 |

## Interactive Dashboard

EventPulse includes an interactive dashboard built with Streamlit and Plotly.

The dashboard presents analytical metrics and visualizations to help users explore ticket sales, revenue, attendance, and conversion performance.

## How to Run the Project

### 1. Clone or Open the Project

Open the EventPulse project directory in your terminal.

### 2. Create and Activate a Virtual Environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root and configure the required PII hashing salt.

Keep `.env` private and never commit it to Git.

### 5. Generate the Source Database

```bash
python src/generate/gen_db.py
```

### 6. Run the Data Pipeline

```bash
python -m src.transform.pipeline
```

### 7. Create Data Warehouse Tables

Execute `src/warehouse/create_tables.sql` using SQLite to create the dimension and fact tables.

**Note:** Run this script only when setting up a new, empty warehouse. It contains DROP statements and will delete existing warehouse tables and their data.

### 8. Load Data into the Data Warehouse

```bash
python src/warehouse/load.py
```

### 9. Create KPI Views

```bash
python src/warehouse/create_views.py
```

### 10. Run Data Warehouse Tests

```bash
python src/warehouse/test_warehouse.py
```

### 11. Run the Dashboard

```bash
streamlit run app.py
```

## Team Contributions

This project is developed collaboratively by three team members:

- **Member 1:** Data pipeline and database.
- **Member 2:** Data logs and cleaning.
- **Member 3:** Events data, analysis, and dashboard.

## Project Information

**Project:** EventPulse

**Field:** Data Engineering

**Course:** SE1505

**University:** Al-Baha University