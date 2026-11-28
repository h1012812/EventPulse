import os
import re
import pandas as pd


# Regex pattern to detect plain email addresses
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Regex pattern to detect unmasked 13-16 digit card numbers
RAW_CARD_PATTERN = re.compile(r"(?<!\*)\b(?:\d[ -]*?){13,16}\b")


# Scan a single DataFrame for sensitive personal data leaks
def scan_dataframe(df, source_name):
    findings = []

    if "full_name" in df.columns:
        findings.append(f"[{source_name}] Column 'full_name' is still present.")

    for col in df.columns:
        series = df[col].dropna().astype(str)
        if series.empty:
            continue

        # Check for unhashed email addresses
        if series.str.contains(EMAIL_PATTERN, regex=True).any():
            findings.append(f"[{source_name}] Unmasked email found in column '{col}'.")

        # Check for unmasked card numbers in card-related columns
        if "card" in col.lower():
            if series.str.contains(RAW_CARD_PATTERN, regex=True).any():
                findings.append(f"[{source_name}] Unmasked card number found in column '{col}'.")

    return findings


# Scan all Parquet files in the clean directory and fail if leaks exist
def run_pii_scan(clean_dir="data/clean"):
    if not os.path.exists(clean_dir):
        raise FileNotFoundError(f"Clean directory not found: {clean_dir}")

    all_findings = []

    for root, _, files in os.walk(clean_dir):
        for filename in files:
            if filename.endswith(".parquet"):
                file_path = os.path.join(root, filename)
                df = pd.read_parquet(file_path)
                rel_path = os.path.relpath(file_path, clean_dir)
                all_findings.extend(scan_dataframe(df, rel_path))

    if all_findings:
        details = "\n".join(all_findings)
        raise RuntimeError(f"PII scan failed! Leaks detected:\n{details}")

    print("PII scan passed")
    return True


if __name__ == "__main__":
    run_pii_scan()