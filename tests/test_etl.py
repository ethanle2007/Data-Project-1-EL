"""Automated tests for the ETL pipeline. Inputs are small and fixed."""
from pathlib import Path

import pandas as pd
import pytest

from src import etl

FIXTURES = Path(__file__).parent / "fixtures"
SMALL = FIXTURES / "day_small.csv"


def test_extract_reads_all_seven_rows_with_expected_fields():
    raw = etl.extract(SMALL)
    assert len(raw) == 7
    assert list(raw.columns) == ["instant", "dteday", "cnt"]
    assert raw.iloc[0].to_dict() == {"instant": "1", "dteday": "2011-01-01", "cnt": "100"}


def test_extract_raises_clear_error_when_required_column_missing(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("instant,dteday\n1,2011-01-01\n")
    with pytest.raises(ValueError, match="cnt"):
        etl.extract(bad)


def test_transform_sums_rentals_per_month_and_computes_daily_average():
    summary, _ = etl.transform(etl.extract(SMALL))
    assert summary.to_dict("records") == [
        {"year_month": "2011-01", "total_rentals": 300, "days": 2, "avg_daily_rentals": 150.0},
        {"year_month": "2011-02", "total_rentals": 700, "days": 2, "avg_daily_rentals": 350.0},
    ]


def test_transform_rejects_missing_count_and_invalid_date_and_drops_duplicate():
    _, stats = etl.transform(etl.extract(SMALL))
    assert stats["rejected"] == 2            # blank cnt (2011-01-03) + 'not-a-date'
    assert stats["duplicates_removed"] == 1  # 2011-01-02 appears twice
    assert stats["written"] == 2


def test_load_writes_csv_with_expected_columns_and_values(tmp_path):
    summary = pd.DataFrame(
        [{"year_month": "2011-01", "total_rentals": 300, "days": 2, "avg_daily_rentals": 150.0}]
    )
    out = etl.load(summary, tmp_path / "nested" / "out")
    assert out.name == "monthly_rentals.csv"
    saved = pd.read_csv(out)
    assert list(saved.columns) == etl.OUTPUT_COLUMNS
    assert saved.iloc[0].tolist() == ["2011-01", 300, 2, 150.0]


def test_complete_pipeline_on_fixed_sample_matches_expected_output(tmp_path):
    stats = etl.run(SMALL, tmp_path)
    actual = pd.read_csv(tmp_path / "monthly_rentals.csv")
    expected = pd.read_csv(FIXTURES / "expected_monthly_rentals.csv")
    pd.testing.assert_frame_equal(actual, expected)
    assert (stats["read"], stats["rejected"], stats["written"]) == (7, 2, 2)


def test_complete_pipeline_on_project_sample_matches_expected_output(tmp_path):
    root = Path(__file__).parent.parent
    etl.run(root / "data" / "day_sample.csv", tmp_path)
    actual = pd.read_csv(tmp_path / "monthly_rentals.csv")
    expected = pd.read_csv(FIXTURES / "expected_sample_monthly_rentals.csv")
    pd.testing.assert_frame_equal(actual, expected)


def test_full_dataset_has_24_months_and_expected_total(tmp_path):
    root = Path(__file__).parent.parent
    stats = etl.run(root / "data" / "day.csv", tmp_path)
    saved = pd.read_csv(tmp_path / "monthly_rentals.csv")
    assert (stats["read"], stats["rejected"], stats["duplicates_removed"]) == (731, 0, 0)
    assert len(saved) == 24
    assert saved["total_rentals"].sum() == 3292679
