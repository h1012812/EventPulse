
import os
import re
import ipaddress
import pandas as pd


# Regex pattern to detect plain email addresses
EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)

# Regex pattern to detect unmasked 13-16 digit card numbers
RAW_CARD_PATTERN = re.compile(
    r"(?<!\*)\b(?:\d[ -]*?){13,16}\b"
)

# Regex pattern to detect Saudi mobile phone numbers
# Supports 05XXXXXXXX, 5XXXXXXXX, +9665XXXXXXXX and 009665XXXXXXXX
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:(?:\+966|00966)[ -]?)?0?5(?:[ -]?\d){8}(?!\d)"
)

# Regex pattern to detect IPv4 addresses
IP_PATTERN = re.compile(
    r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"
)

# SHA256 hash pattern (64 hexadecimal characters)
SHA256_PATTERN = re.compile(
    r"^[a-fA-F0-9]{64}$"
)


# Check whether a value contains an unmasked IPv4 address
def contains_unmasked_ip(value):
    for match in IP_PATTERN.finditer(str(value)):
        try:
            ip = ipaddress.IPv4Address(match.group())

            # The current mask_ip function replaces the last octet with 0.
            # Treat this format as masked.
            if str(ip).split(".")[-1] == "0":
                continue

            return True

        except ipaddress.AddressValueError:
            continue

    return False


# Scan a single DataFrame for sensitive personal data leaks
def scan_dataframe(df, source_name):
    findings = []

    # Check whether full_name column still exists
    if "full_name" in df.columns:
        findings.append(
            f"[{source_name}] Column 'full_name' is still present."
        )

    for col in df.columns:
        series = df[col].dropna().astype(str)

        if series.empty:
            continue

        # Check for unhashed email addresses
        if series.str.contains(EMAIL_PATTERN, regex=True).any():
            findings.append(
                f"[{source_name}] Unmasked email found in column '{col}'."
            )

        # Check for unmasked card numbers in card-related columns
        if "card" in col.lower():
            if series.str.contains(RAW_CARD_PATTERN, regex=True).any():
                findings.append(
                    f"[{source_name}] Unmasked card number found in column '{col}'."
                )

        # Exclude valid SHA256 hashes from phone and IP scanning
        non_hash_values = series[
            ~series.str.fullmatch(SHA256_PATTERN)
        ]

        # Check for unmasked Saudi mobile phone numbers
        if non_hash_values.str.contains(
            PHONE_PATTERN, regex=True
        ).any():
            findings.append(
                f"[{source_name}] Unmasked phone number found in column '{col}'."
            )

        # Check for unmasked IPv4 addresses
        if non_hash_values.apply(
            contains_unmasked_ip
        ).any():
            findings.append(
                f"[{source_name}] Unmasked IP address found in column '{col}'."
            )

    return findings


# Scan all Parquet files in the clean directory
# and fail if sensitive data leaks are detected
def run_pii_scan(clean_dir="data/clean"):

    if not os.path.exists(clean_dir):
        raise FileNotFoundError(
            f"Clean directory not found: {clean_dir}"
        )

    all_findings = []

    for root, _, files in os.walk(clean_dir):
        for filename in files:

            if filename.endswith(".parquet"):

                file_path = os.path.join(root, filename)

                df = pd.read_parquet(file_path)

                rel_path = os.path.relpath(
                    file_path, clean_dir
                )

                all_findings.extend(
                    scan_dataframe(df, rel_path)
                )

    if all_findings:
        details = "\n".join(all_findings)

        raise RuntimeError(
            f"PII scan failed! Leaks detected:\n{details}"
        )

    print("PII scan passed")
    return True


if __name__ == "__main__":
    run_pii_scan()
