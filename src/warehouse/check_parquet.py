
import pandas as pd
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

STAGING_DIR = PROJECT_ROOT / "data" / "staging"


tables = [
    "customers",
    "organizers",
    "orders",
    "order_items",
    "payments"
]


for table in tables:

    file_path = STAGING_DIR / f"{table}.parquet"

    df = pd.read_parquet(file_path)

    print("\n" + "=" * 40)
    print(f"TABLE: {table}")
    print("=" * 40)

    print("Columns:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)
