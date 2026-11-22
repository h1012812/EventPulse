
import pandas as pd


# Hide all card digits except the last four
def mask_card(card_number):
    if pd.isna(card_number):
        return card_number

    card_number = str(card_number).replace(" ", "")

    return "*" * max(0, len(card_number) - 4) + card_number[-4:]


# Replace the last part of an IPv4 address with 0
def mask_ip(ip):
    if pd.isna(ip):
        return ip

    ip = str(ip).strip()
    parts = ip.split(".")

    if len(parts) == 4:
        return ".".join(parts[:3] + ["0"])

    return ip


# Apply privacy masking to available columns
def mask_pii(df):
    df = df.copy()

    if "card_number" in df.columns:
        df["card_number"] = df["card_number"].apply(mask_card)

    if "ip_address" in df.columns:
        df["ip_address"] = df["ip_address"].apply(mask_ip)

    return df


# Test the masking functions
if __name__ == "__main__":

    test_data = pd.DataFrame({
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
