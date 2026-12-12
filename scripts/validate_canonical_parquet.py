#!/usr/bin/env python3
"""Check canonical complete-master Parquet structure and release counts."""
from __future__ import annotations
import argparse
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ROWS = 5_673_968
EXPECTED_INDICATORS = 94
REQUIRED = {
    "country_code", "country_name", "year", "period", "indicator_code", "indicator_name",
    "indicator_category", "value", "unit", "frequency", "age_group", "sex", "economic_sector",
    "occupation_code", "occupation_name", "region_code", "region_name", "classification_system",
    "observation_type", "source_provider", "source_dataset_id", "source_url", "retrieval_date",
    "observation_status", "methodology_notes", "comparability_status", "nationality",
}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path, help="Approved canonical Parquet file")
    args = parser.parse_args()
    p = args.parquet if args.parquet.is_absolute() else ROOT / args.parquet
    p = p.resolve()
    if not p.is_file(): parser.error(f"Parquet not found: {p}")
    literal = p.as_posix().replace("'", "''")
    con = duckdb.connect(database=":memory:", read_only=False)
    try:
        con.execute(f"CREATE VIEW master AS SELECT * FROM read_parquet('{literal}')")
        columns = {r[0] for r in con.execute("DESCRIBE master").fetchall()}
        rows, indicators, projections, missing_trace = con.execute("""
          SELECT count(*), count(DISTINCT indicator_code),
                 count(*) FILTER (WHERE observation_type='Projection'),
                 count(*) FILTER (WHERE source_provider IS NULL OR source_dataset_id IS NULL OR source_url IS NULL)
          FROM master
        """).fetchone()
        invalid_geo = con.execute("""SELECT count(*) FROM master
          WHERE country_code NOT IN ('AT','DE','CH','EU27_2020')""").fetchone()[0]
    finally:
        con.close()
    checks = {
        "row_count": rows == EXPECTED_ROWS,
        "indicator_count": indicators == EXPECTED_INDICATORS,
        "required_columns": REQUIRED.issubset(columns),
        "no_missing_source_traceability": missing_trace == 0,
        "valid_geography_codes": invalid_geo == 0,
    }
    print(f"rows={rows:,}; indicators={indicators}; projections={projections}; columns={len(columns)}")
    for name, passed in checks.items(): print(f"{name}: {'PASS' if passed else 'FAIL'}")
    return 0 if all(checks.values()) else 1

if __name__ == "__main__": raise SystemExit(main())
