
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"


def get_missing_mask(df):
    missing = df.isna().copy()

    for column in df.select_dtypes(include=["object", "string"]).columns:
        missing[column] = (
            missing[column]
            | df[column].astype("string").str.strip().eq("").fillna(False)
        )

    return missing


def count_missing(df):
    return int(get_missing_mask(df).sum().sum())


def count_handled_missing(df):
    missing = get_missing_mask(df)
    handled = 0

    for column in df.columns:
        flag_column = f"{column}_missing"

        if flag_column in df.columns:
            flags = df[flag_column].fillna(False).astype(bool)
            handled += int((missing[column] & flags).sum())

    return handled


def count_unresolved_missing(df):
    return count_missing(df) - count_handled_missing(df)


def count_duplicates(df):
    return int(df.duplicated().sum())


def generate_quality_report(raw_tables, cleaned_tables):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = []

    for table_name, raw_df in raw_tables.items():
        clean_df = cleaned_tables.get(table_name)

        if clean_df is None:
            continue

        missing_before = count_missing(raw_df)
        missing_after = count_missing(clean_df)
        handled_missing = count_handled_missing(clean_df)
        unresolved_missing = count_unresolved_missing(clean_df)

        report.append({
            "table_name": table_name,
            "rows_before": len(raw_df),
            "rows_after": len(clean_df),
            "missing_before": missing_before,
            "missing_after": missing_after,
            "handled_missing": handled_missing,
            "unresolved_missing": unresolved_missing,
            "duplicates_before": count_duplicates(raw_df),
            "duplicates_after": count_duplicates(clean_df)
        })

    report_df = pd.DataFrame(report)

    output_path = REPORT_DIR / "data_quality_report.csv"
    report_df.to_csv(output_path, index=False)

    print(f"\nData quality report saved to: {output_path}")
    print(report_df.to_string(index=False))

    return report_df
