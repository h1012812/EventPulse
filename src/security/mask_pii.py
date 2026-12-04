import hashlib
import os
from pathlib import Path

import pandas as pd


# Load secret salt from environment variable or the project's .env file
def _get_hash_salt():
    salt = os.getenv("PII_HASH_SALT")
    if salt:
        return salt

    # .env is looked up in the project root, no matter where the script is run from
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8-sig") as file:
            for line in file:
                line = line.strip()
                if line.startswith("PII_HASH_SALT="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")

    # No fallback on purpose: hashing with a public default salt is not secure
    raise RuntimeError(
        "PII_HASH_SALT is missing. Copy .env.example to .env and set a secret."
    )


HASH_SALT = _get_hash_salt()


# Normalize value to lowercase and hash with SHA-256 + secret salt
def hash_value(value):
    if pd.isna(value):
        return value

    normalized = str(value).strip().lower()
    if normalized in ("", "none", "nan"):
        return value

    payload = f"{normalized}{HASH_SALT}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# Hide all card digits except the last four formatted as **** **** **** XXXX
def mask_card(card_number):
    if pd.isna(card_number):
        return card_number

    digits = "".join(ch for ch in str(card_number) if ch.isdigit())
    if len(digits) < 4:
        return "****"

    return f"**** **** **** {digits[-4:]}"


# Replace the last part of an IPv4 address with 0
def mask_ip(ip):
    if pd.isna(ip):
        return ip

    ip = str(ip).strip()
    parts = ip.split(".")

    if len(parts) == 4:
        return ".".join(parts[:3] + ["0"])

    return ip


# Apply privacy masking, hashing, and column removal to available PII fields
def mask_pii(df):
    df = df.copy()

    # Remove full_name column completely to protect personal identity
    if "full_name" in df.columns:
        df = df.drop(columns=["full_name"])

    # Hash email and phone values one-way using SHA-256 and secret salt
    if "email" in df.columns:
        df["email"] = df["email"].apply(hash_value)

    if "phone" in df.columns:
        df["phone"] = df["phone"].apply(hash_value)

    if "card_number" in df.columns:
        df["card_number"] = df["card_number"].apply(mask_card)

    if "ip_address" in df.columns:
        df["ip_address"] = df["ip_address"].apply(mask_ip)

    return df


# Test the masking functions
if __name__ == "__main__":

    test_data = pd.DataFrame({
        "full_name": ["Sara Alghamdi", "Noura Saad"],
        "email": ["Sara@Example.com", None],
        "phone": ["+966501234567", "0559876543"],
        "card_number": [
            "1234 5678 9012 3456",
            "9876 5432 1098 7654"
        ],
        "ip_address": [
            "192.168.1.25",
            "10.0.0.45"
        ]
    })

    result = mask_pii(test_data)

    print("PII Masking Test Results:")
    print(result)

    print("\nMasking completed successfully!")