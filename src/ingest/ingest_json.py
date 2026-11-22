"""
ingest_json.py  (Member 2 – Phase 1)

Reads the two JSON Lines log files into pandas DataFrames:
  data/raw/clickstream.jsonl
  data/raw/checkins.jsonl

It reads line by line. A broken line is skipped (not a crash) and saved to
data/quarantine/<file>_bad_lines.jsonl so you can show it later.

Use it from another script (e.g. Member 1's ingest_all.py):
    from src.ingest.ingest_json import ingest_json
    tables = ingest_json()      # {"clickstream": DataFrame, "checkins": DataFrame}

Or run it alone from the repo root:
    python src/ingest/ingest_json.py
"""

import json
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
QUARANTINE_DIR = REPO_ROOT / "data" / "quarantine"

SOURCES = {
    "clickstream": RAW_DIR / "clickstream.jsonl",
    "checkins": RAW_DIR / "checkins.jsonl",
}

# The latest counts, so ingest_all.py / logger.py can report them
STATS = {}


def read_jsonl(path):
    """Read a .jsonl file. Returns (DataFrame of good rows, list of bad lines)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run python src/generate/gen_logs.py first.")

    good, bad = [], []
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue  # empty line, nothing to read
            try:
                record = json.loads(line)
            except json.JSONDecodeError as err:
                bad.append({"line_no": line_no, "error": str(err), "raw": line})
                continue
            if not isinstance(record, dict):
                bad.append({"line_no": line_no, "error": "not a JSON object", "raw": line})
                continue
            good.append(record)

    return pd.DataFrame(good), bad


def save_bad_lines(name, bad):
    """Save skipped lines to data/quarantine/ (only if there are any)."""
    if not bad:
        return None
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    out = QUARANTINE_DIR / f"{name}_bad_lines.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for item in bad:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return out


def ingest_source(name):
    df, bad = read_jsonl(SOURCES[name])
    save_bad_lines(name, bad)
    STATS[name] = {"rows_read": len(df), "rows_rejected": len(bad)}
    print(f"{name}: {len(df):,} rows loaded, {len(bad)} broken lines skipped")
    return df


def ingest_clickstream():
    return ingest_source("clickstream")


def ingest_checkins():
    return ingest_source("checkins")


def ingest_json():
    """Read both log files. Returns {"clickstream": df, "checkins": df}."""
    return {"clickstream": ingest_clickstream(), "checkins": ingest_checkins()}


if __name__ == "__main__":
    tables = ingest_json()
    for name, df in tables.items():
        print(f"\n--- {name}: first 3 rows ---")
        print(df.head(3).to_string())
        print(f"columns: {list(df.columns)}")
