"""
benchmark.py  (Phase 2 – compression test)

Saves the clickstream in four ways and compares them:
  CSV, Parquet + snappy, Parquet + gzip, Parquet + zstd

For each one it measures the file size, the write time and the read time
(the middle value of several runs, so one slow run doesn't skew it).

Outputs (these go to GitHub, they hold no personal data):
  reports/compression_results.csv   -> the numbers
  reports/compression_chart.html    -> the chart. Open it in Chrome and click the
                                       camera icon (top right) to download a PNG for the slides.

Run from the repo root, after gen_logs.py:
    python src/storage/benchmark.py
"""

import statistics
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "ingest"))

from ingest_json import SOURCES, read_jsonl

REPORTS_DIR = PROJECT_ROOT / "reports"
READ_RUNS = 5
WRITE_RUNS = 3

FORMATS = [
    # label,              file name,                  compression
    ("CSV",               "clickstream.csv",          None),
    ("Parquet + snappy",  "clickstream_snappy.parquet", "snappy"),
    ("Parquet + gzip",    "clickstream_gzip.parquet",   "gzip"),
    ("Parquet + zstd",    "clickstream_zstd.parquet",   "zstd"),
]

CSV_COLOR = "#9c9c9c"      # grey: the format we're comparing against
PARQUET_COLOR = "#257de0"  # blue: Parquet
TEXT_COLOR = "#191919"
MUTED_TEXT = "#666666"


def write(df, path, compression):
    if compression is None:
        df.to_csv(path, index=False)
    else:
        df.to_parquet(path, engine="pyarrow", index=False, compression=compression)


def read(path, compression):
    if compression is None:
        return pd.read_csv(path)
    return pd.read_parquet(path, engine="pyarrow")


def median_ms(function, runs):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        function()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def run_benchmark(df):
    results = []
    with tempfile.TemporaryDirectory() as tmp:  # test files are deleted afterwards
        for label, file_name, compression in FORMATS:
            path = Path(tmp) / file_name
            write_ms = median_ms(lambda: write(df, path, compression), WRITE_RUNS)
            read_ms = median_ms(lambda: read(path, compression), READ_RUNS)
            results.append({
                "format": label,
                "size_mb": round(path.stat().st_size / 1024 / 1024, 2),
                "write_ms": round(write_ms),
                "read_ms": round(read_ms),
            })
            print(f"  done: {label}")

    results = pd.DataFrame(results)
    csv_size = results.loc[results["format"] == "CSV", "size_mb"].iloc[0]
    results["size_vs_csv"] = (results["size_mb"] / csv_size * 100).round().astype(int).astype(str) + "%"
    return results


def make_chart(results, n_rows):
    labels = results["format"].tolist()
    colors = [CSV_COLOR if f == "CSV" else PARQUET_COLOR for f in labels]

    fig = make_subplots(
        rows=1, cols=2, horizontal_spacing=0.18,
        subplot_titles=("File size (MB) · smaller is better", "Read time (ms) · smaller is better"),
    )
    for col, (field, unit) in enumerate([("size_mb", "MB"), ("read_ms", "ms")], start=1):
        fig.add_trace(go.Bar(
            x=results[field], y=labels, orientation="h",
            marker=dict(color=colors, cornerradius=4),
            width=0.4,
            text=[f"{v:g} {unit}" for v in results[field]],
            textposition="outside", cliponaxis=False,
            textfont=dict(color=TEXT_COLOR, size=13),
            hovertemplate="%{y}: %{x} " + unit + "<extra></extra>",
            showlegend=False,
        ), row=1, col=col)
        fig.update_xaxes(showgrid=True, gridcolor="#ececec", zeroline=True, zerolinecolor="#bdbdbd",
                         tickfont=dict(color=MUTED_TEXT), range=[0, results[field].max() * 1.25],
                         row=1, col=col)
        fig.update_yaxes(autorange="reversed", tickfont=dict(color=TEXT_COLOR, size=13), row=1, col=col)

    fig.update_layout(
        title=dict(text=f"Clickstream storage: CSV vs Parquet ({n_rows:,} rows)",
                   font=dict(size=18, color=TEXT_COLOR)),
        plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family="Helvetica, Arial, sans-serif", color=TEXT_COLOR),
        height=380, width=1000, margin=dict(l=20, r=40, t=90, b=40),
    )
    fig.update_annotations(font=dict(size=13, color=MUTED_TEXT))
    return fig


def main():
    print("Reading clickstream.jsonl...")
    df, bad = read_jsonl(SOURCES["clickstream"])
    print(f"{len(df):,} rows ({len(bad)} broken lines skipped)\n")

    print("Testing each format...")
    results = run_benchmark(df)

    REPORTS_DIR.mkdir(exist_ok=True)
    results_path = REPORTS_DIR / "compression_results.csv"
    chart_path = REPORTS_DIR / "compression_chart.html"
    results.to_csv(results_path, index=False)
    make_chart(results, len(df)).write_html(
        chart_path, include_plotlyjs="cdn",
        config={"toImageButtonOptions": {"format": "png", "filename": "compression_chart", "scale": 2}},
    )

    print("\n" + results.to_string(index=False))
    parquet = results[results["format"] != "CSV"]
    print(f"\nSmallest file: {parquet.loc[parquet['size_mb'].idxmin(), 'format']}")
    print(f"Fastest read:  {parquet.loc[parquet['read_ms'].idxmin(), 'format']}")
    print(f"\nSaved {results_path.relative_to(PROJECT_ROOT)} and {chart_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
