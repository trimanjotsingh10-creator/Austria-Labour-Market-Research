#!/usr/bin/env python3
"""Create a portable DuckDB view over the canonical complete-master Parquet."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]


def sql_literal(path: Path) -> str:
    return path.as_posix().replace("'", "''")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--parquet", type=Path,
        default=Path("data/austria_labour_market_complete_master.parquet"),
        help="Path to the separately obtained canonical Parquet (default: relative to repository root).",
    )
    parser.add_argument(
        "--database", type=Path, default=Path("database/austria_research.duckdb"),
        help="DuckDB file to create/update (default: relative to repository root).",
    )
    args = parser.parse_args()
    parquet = args.parquet if args.parquet.is_absolute() else ROOT / args.parquet
    database = args.database if args.database.is_absolute() else ROOT / args.database
    database = database.resolve()
    if not parquet.is_file():
        parser.error(f"Canonical Parquet not found: {parquet}. Obtain the approved dataset first; see data/README.md.")
    # Store a repository-relative path when the Parquet lives under the checkout.
    resolved_parquet = parquet.resolve()
    try:
        view_path = resolved_parquet.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        # An explicitly supplied external data path remains configurable, but is
        # necessarily absolute in this local DuckDB view until the dataset is placed in-repo.
        view_path = resolved_parquet.as_posix()
    database.parent.mkdir(parents=True, exist_ok=True)

    os.chdir(ROOT)
    con = duckdb.connect(str(database))
    try:
        con.execute(
            "CREATE OR REPLACE VIEW complete_labour_market_data AS "
            f"SELECT * FROM read_parquet('{sql_literal(Path(view_path))}')"
        )
        count, indicators = con.execute(
            "SELECT count(*), count(DISTINCT indicator_code) FROM complete_labour_market_data"
        ).fetchone()
        print(f"view=complete_labour_market_data rows={count:,} indicators={indicators}")
        if count != 5_673_968 or indicators != 94:
            raise SystemExit("Dataset does not match the canonical 5,673,968-row / 94-indicator release metadata.")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
