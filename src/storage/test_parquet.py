import pandas as pd
from pathlib import Path
from pandas.testing import assert_frame_equal
from src.storage.parquet_io import save_parquet, load_parquet

# Create sample data
original_data = pd.DataFrame({
    "customer_id": ["C0001", "C0002", "C0003"],
    "name": ["Ahmed", "Sara", "Omar"],
    "amount": [150, 200, 300]
})

# Project directory
ROOT = Path(__file__).resolve().parents[2]

# Parquet file path
file_path = ROOT / "data" / "staging" / "test_data.parquet"

# Save data
save_parquet(original_data, file_path)

# Load data
loaded_data = load_parquet(file_path)

# Compare original and loaded data
assert_frame_equal(original_data, loaded_data)

print("\nSUCCESS: Original and loaded data are identical!")