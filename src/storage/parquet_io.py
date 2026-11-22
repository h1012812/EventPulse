import pandas as pd
from pathlib import Path


def save_parquet(df, file_path):
    """
    Save a Pandas DataFrame as a Parquet file.
    """
    file_path = Path(file_path)

    # Create folder if it does not exist
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Save DataFrame
    df.to_parquet(
        file_path,
        engine="pyarrow",
        index=False
    )

    print(f"Saved successfully: {file_path}")


def load_parquet(file_path):
    """
    Load a Parquet file into a Pandas DataFrame.
    """
    df = pd.read_parquet(
        file_path,
        engine="pyarrow"
    )

    print(f"Loaded successfully: {file_path}")

    return df