
import shutil
from pathlib import Path

import pandas as pd


def save_parquet(
    df,
    file_path,
    compression="zstd",
    partition_cols=None
):
    """
    Save a Pandas DataFrame as a Parquet file.

    Supports normal Parquet files and partitioned folders.
    """

    file_path = Path(file_path)

    file_path.parent.mkdir(parents=True, exist_ok=True)

    if partition_cols:

        if file_path.exists():
            shutil.rmtree(file_path)

    df.to_parquet(
        file_path,
        engine="pyarrow",
        index=False,
        compression=compression,
        partition_cols=partition_cols
    )

    print(f"Saved successfully: {file_path}")


def load_parquet(file_path):
    """
    Load a Parquet file or partitioned Parquet folder.
    """

    df = pd.read_parquet(
        file_path,
        engine="pyarrow"
    )

    print(f"Loaded successfully: {file_path}")

    return df
