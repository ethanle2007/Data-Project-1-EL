"""Containerized ETL pipeline: monthly bike rentals from the UCI Bike Sharing day.csv.

Stages (each its own function):
    extract   -> read the CSV into a DataFrame (all values kept as text)
    transform -> parse dates, coerce counts, drop invalid rows and duplicates,
                 derive year_month, aggregate rentals per month
    load      -> write the summary to <output_dir>/monthly_rentals.csv
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

import pandas as pd

LOG = logging.getLogger("etl")

REQUIRED_COLUMNS = ["dteday", "cnt"]
OUTPUT_NAME = "monthly_rentals.csv"
OUTPUT_COLUMNS = ["year_month", "total_rentals", "days", "avg_daily_rentals"]


def extract(path: str | Path) -> pd.DataFrame:
    """Read the daily bike-sharing CSV; every field stays a string for safe validation."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Input is missing required column(s): {missing}")
    return df


def transform(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean the rows and aggregate rentals by month.

    Steps: (1) convert dteday to dates and cnt to integers, rejecting rows where
    either is missing or invalid; (2) keep one row per date; (3) derive
    year_month; (4) sum rentals per month, count days and compute the daily mean.
    Returns the summary and a stats dict (read / rejected / duplicates / written).
    """
    df = raw.copy()
    df["dteday"] = pd.to_datetime(df["dteday"], format="%Y-%m-%d", errors="coerce")
    df["cnt"] = pd.to_numeric(df["cnt"], errors="coerce")

    valid = df["dteday"].notna() & df["cnt"].notna() & (df["cnt"] >= 0)
    rejected = int((~valid).sum())
    df = df[valid]

    before = len(df)
    df = df.drop_duplicates(subset="dteday", keep="first")
    duplicates = before - len(df)

    df = df.assign(year_month=df["dteday"].dt.strftime("%Y-%m"), cnt=df["cnt"].astype(int))
    summary = (
        df.groupby("year_month", as_index=False)
        .agg(total_rentals=("cnt", "sum"), days=("cnt", "size"))
        .sort_values("year_month")
    )
    summary["avg_daily_rentals"] = (summary["total_rentals"] / summary["days"]).round(2)
    summary = summary[OUTPUT_COLUMNS].reset_index(drop=True)

    stats = {
        "read": len(raw),
        "rejected": rejected,
        "duplicates_removed": duplicates,
        "written": len(summary),
    }
    return summary, stats


def load(summary: pd.DataFrame, output_dir: str | Path) -> Path:
    """Write the summary CSV into output_dir (created if needed) and return its path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / OUTPUT_NAME
    summary.to_csv(out_path, index=False)
    return out_path


def run(input_path: str | Path, output_dir: str | Path) -> dict:
    """Run extract -> transform -> load and return run statistics."""
    start = time.perf_counter()
    raw = extract(input_path)
    summary, stats = transform(raw)
    out_path = load(summary, output_dir)
    stats["elapsed_seconds"] = round(time.perf_counter() - start, 3)
    stats["output"] = str(out_path)
    return stats


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point. Paths come from flags or environment variables."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", default=os.getenv("ETL_INPUT", "data/day_sample.csv"))
    parser.add_argument("--output-dir", default=os.getenv("ETL_OUTPUT_DIR", "output"))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        stats = run(args.input, args.output_dir)
    except (OSError, ValueError) as err:
        LOG.error("Pipeline failed: %s", err)
        return 1
    LOG.info(
        "records read=%d rejected=%d duplicates removed=%d months written=%d elapsed=%.3fs",
        stats["read"], stats["rejected"], stats["duplicates_removed"],
        stats["written"], stats["elapsed_seconds"],
    )
    LOG.info("saved %s", stats["output"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
