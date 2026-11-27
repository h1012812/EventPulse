
import pandas as pd
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"


def count_missing(df):
    """Count missing and empty values."""

    missing = df.isna()

    for column in df.select_dtypes(include=["object", "string"]).columns:
        missing[column] = (
            missing[column]
            | df[column].astype("string").str.strip().eq("").fillna(False)
        )

    return int(missing.sum().sum())


def count_duplicates(df):
    """Count completely duplicated rows."""

    return int(df.duplicated().sum())


def generate_quality_report(raw_tables, cleaned_tables):
    """Compare data quality before and after cleaning."""

    print("\nGenerating data quality report...")

    report = []

    for table_name, raw_df in raw_tables.items():

        clean_df = cleaned_tables.get(
            table_name,
            pd.DataFrame()
        )

        report.append({
            "table_name": table_name,

            "rows_before": len(raw_df),
            "rows_after": len(clean_df),

            "missing_before": count_missing(raw_df),
            "missing_after": count_missing(clean_df),

            "duplicates_before": count_duplicates(raw_df),
            "duplicates_after": count_duplicates(clean_df)
        })

    report_df = pd.DataFrame(report)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "quality_report.csv"

    report_df.to_csv(
        report_path,
        index=False
    )

    print("\n========== DATA QUALITY REPORT ==========")

    print(report_df.to_string(index=False))

    print("\n==========================================")

    print(f"\nReport saved to: {report_path}")

    return report_df


if __name__ == "__main__":
    print("quality_report.py is ready.")
