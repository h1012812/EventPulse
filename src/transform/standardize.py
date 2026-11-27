
import pandas as pd
import re


# 1. Standardize column names
def standardize_columns(df):
    df = df.copy()

    df.columns = [
        re.sub(
            r"_+",
            "_",
            re.sub(
                r"[^a-zA-Z0-9]+",
                "_",
                str(col).strip().lower()
            )
        ).strip("_")
        for col in df.columns
    ]

    if df.columns.duplicated().any():
        duplicates = df.columns[
            df.columns.duplicated()
        ].tolist()

        raise ValueError(
            f"Duplicate columns after standardization: {duplicates}"
        )

    return df


# 2. Standardize city names
def standardize_city(value):
    if pd.isna(value):
        return value

    return " ".join(
        str(value).strip().split()
    ).title()


# 3. Standardize prices
def standardize_price(value):
    if pd.isna(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    value = str(value).replace(",", "").strip()

    match = re.search(
        r"[-+]?\d*\.?\d+",
        value
    )

    if not match:
        return None

    try:
        return float(match.group())
    except ValueError:
        return None


# 4. Standardize date columns
def standardize_dates(df, date_columns):
    df = df.copy()

    for column in date_columns:
        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

    return df


# 5. Validate expected columns
def validate_columns(df, expected_columns):
    missing = set(expected_columns) - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    return True


# 6. Validate data types
def validate_data_types(df, expected_types):
    errors = []

    for column, expected_type in expected_types.items():

        if column not in df.columns:
            errors.append(
                f"Missing column: {column}"
            )
            continue

        actual_type = df[column].dtype

        if expected_type == "object":
            valid = (
                pd.api.types.is_object_dtype(actual_type)
                or pd.api.types.is_string_dtype(actual_type)
            )

        elif expected_type == "datetime":
            valid = pd.api.types.is_datetime64_any_dtype(
                actual_type
            )

        else:
            valid = pd.api.types.is_dtype_equal(
                actual_type,
                expected_type
            )

        if not valid:
            errors.append(
                f"Wrong type for {column}: "
                f"expected {expected_type}, got {actual_type}"
            )

    if errors:
        raise TypeError("\n".join(errors))

    return True


# 7. Main standardization function
def standardize_dataframe(
    df,
    date_columns=None,
    price_columns=None
):
    df = standardize_columns(df)

    if date_columns:
        df = standardize_dates(
            df,
            date_columns
        )

    if price_columns:
        for column in price_columns:
            if column in df.columns:
                df[column] = pd.to_numeric(
                    df[column].apply(standardize_price),
                    errors="coerce"
                )

    if "city" in df.columns:
        df["city"] = df["city"].apply(
            standardize_city
        )

    return df


# 8. Test the code
if __name__ == "__main__":

    data = pd.DataFrame({
        "Customer ID": ["C0001", "C0002"],
        "City": ["jeddah", "riyadh"],
        "Price": ["150 SAR", "200 SAR"],
        "Order Date": [
            "2025-01-01",
            "2025-02-01"
        ]
    })

    result = standardize_dataframe(
        data,
        date_columns=["order_date"],
        price_columns=["price"]
    )

    validate_columns(
        result,
        [
            "customer_id",
            "city",
            "price",
            "order_date"
        ]
    )

    validate_data_types(
        result,
        {
            "customer_id": "object",
            "city": "object",
            "price": "float64",
            "order_date": "datetime"
        }
    )

    print("Standardization completed!")
    print(result)

    print("\nData types:")
    print(result.dtypes)

    print("\nColumn types validated successfully!")
 