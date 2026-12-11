# Bike Sharing ETL Pipeline

Data Project 1 - DS 2022. A single Docker container extracts the UCI **Bike Sharing** daily data, cleans it, aggregates rentals **per month**, and saves the result to a host-mounted folder.

| Stage | Function (`src/etl.py`) | Responsibility |
|---|---|---|
| Extract | `extract()` | Read `day.csv` as text; check that `dteday` and `cnt` exist |
| Transform | `transform()` | Parse dates, convert `cnt` to integers, **reject** invalid/missing rows, **drop duplicate days**, derive `year_month`, sum rentals per month, compute average per day |
| Load | `load()` | Write `monthly_rentals.csv` to the output directory |

## Data source

[Bike Sharing Dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) (`day.csv`),
UCI Machine Learning Repository. Fanaee-T, Hadi, and Gama, Joao, "Event labeling combining
ensemble detectors and background knowledge", *Progress in Artificial Intelligence* (2013).
Licensed CC BY 4.0.

- `data/day.csv` is the complete original file (731 days, 01/01/2011 to 12/31/2012).
- `data/day_sample.csv` is the **default input**: the first 40 real days (Jan 1 - Feb 9, 2011)
  plus three rows added on purpose to exercise the cleaning steps: one duplicate day
  (01/10/2022), one blank `cnt` (02/20/2011) and one non-numeric `cnt` (02/11/2011).

## Requirements

Only **Docker**. Nothing else needs to be installed on the host.

## Build, run, test

```bash
# 1. Build the image
docker build -t bike-etl .

# 2. Run the full pipeline on the sample (results land in ./output on your machine)
mkdir -p output
docker run --rm -v "$(pwd)/output:/app/output" bike-etl

# 3. Run all automated tests inside the container (exits nonzero if any test fails)
docker run --rm --entrypoint pytest bike-etl -q
```

### Run the published image (no build needed)

```bash
mkdir -p output
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/ethanle2007/bike-etl:v1.0
```

On Windows PowerShell use `${PWD}` instead of `$(pwd)`.

### Run on the full dataset (optional)

`data/day.csv` is already inside the image:

```bash
docker run --rm -v "$(pwd)/output:/app/output" -e ETL_INPUT=data/day.csv bike-etl
```

This reads 731 rows and writes 24 months (total rentals 3,292,679).

## Configuration

| Variable / flag | Default | Meaning |
|---|---|---|
| `ETL_INPUT` / `--input` | `data/day_sample.csv` | Input CSV path inside the container |
| `ETL_OUTPUT_DIR` / `--output-dir` | `output` | Output directory inside the container |

See `.env.example`. Pass a file with `docker run --env-file .env ...`.

## Output

`output/monthly_rentals.csv` on the host. Expected result for the bundled sample:

```csv
year_month,total_rentals,days,avg_daily_rentals
2011-01,38189,31,1231.9
2011-02,13619,9,1513.22
```

The run also logs `records read`, `rejected`, `duplicates removed`, `months written` and
elapsed time:

```
INFO records read=43 rejected=2 duplicates removed=1 months written=2 elapsed=0.008s
```

## Tests (`tests/test_etl.py`)

| Test | Verifies |
|---|---|
| `test_extract_reads_all_seven_rows_with_expected_fields` | Extraction: known input gives expected records and fields |
| `test_extract_raises_clear_error_when_required_column_missing` | Clear error on bad input |
| `test_transform_sums_rentals_per_month_and_computes_daily_average` | Transformation: exact values |
| `test_transform_rejects_missing_count_and_invalid_date_and_drops_duplicate` | Invalid/missing data handling |
| `test_load_writes_csv_with_expected_columns_and_values` | Loading |
| `test_complete_pipeline_on_fixed_sample_matches_expected_output` | Full pipeline vs `tests/fixtures/expected_monthly_rentals.csv` |
| `test_complete_pipeline_on_project_sample_matches_expected_output` | Full pipeline on `data/day_sample.csv` |
| `test_full_dataset_has_24_months_and_expected_total` | Full `data/day.csv`: 731 rows read, 0 rejected, 24 months, total 3,292,679 |

## Project layout

```
src/etl.py            pipeline (extract / transform / load / main)
data/day_sample.csv   sample input (default)
data/day.csv          full original dataset
tests/                tests, fixtures and expected outputs
assets/               architecture diagram
Dockerfile, .dockerignore, pyproject.toml, uv.lock, LICENSE, .env.example
```

## License

MIT - see [LICENSE](LICENSE).

## Architecture Diagram

![image description](https://github.com/ethanle2007/Data-Project-1-EL/blob/main/assets/etl-architecture.png)

