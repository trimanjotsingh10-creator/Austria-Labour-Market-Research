# DuckDB database

The `.duckdb` file is generated locally and is not committed. After placing the approved complete-master Parquet at `data/austria_labour_market_complete_master.parquet`, run `python scripts/initialize_database.py` from the repository root. The initializer accepts a repository-relative or explicit data path, creates the `complete_labour_market_data` view, and checks the canonical row/indicator counts. DuckDB resolves a relative Parquet path to the local checkout path in the persisted view definition, so recreate the ignored database after moving/cloning the checkout. Analysis scripts connect read-only.

The source-project database was not copied because its persistent view contains an absolute path into one user's Documents folder. The staged initializer contains no machine-specific path and derives its default from the repository layout; it regenerates a local database view for each checkout.
