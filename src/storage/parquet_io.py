import shutil
from pathlib import Path

import pandas as pd


def save_parquet(df, file_path, compression="zstd", partition_cols=None):
    """
    Save a Pandas DataFrame as a Parquet file.

    compression:     "zstd" (default), "gzip", "snappy" or None
    partition_cols:  list of columns to split the data by, e.g. ["date"].
                     Then file_path is a folder with one sub-folder per value
                     (date=2025-01-01/, date=2025-01-02/, ...).
    """
    file_path = Path(file_path)

    # Create folder if it does not exist
    file_path.parent.mkdir(parents=True, exist_ok=True)

    if partition_cols:
        # A partitioned table is a folder. Delete the old one first,
        # otherwise running twice would add a second copy of every row.
        if file_path.exists():
            shutil.rmtree(file_path)

    # Save DataFrame
    df.to_parquet(
        file_path,
        engine="pyarrow",
        index=False,
        compression=compression,
        partition_cols=partition_cols,
    )

    print(f"Saved successfully: {file_path}")


def load_parquet(file_path):
    """
    Load a Parquet file (or a partitioned Parquet folder) into a Pandas DataFrame.
    """
    df = pd.read_parquet(
        file_path,
        engine="pyarrow"
    )

    print(f"Loaded successfully: {file_path}")

    return df
