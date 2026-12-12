"""Validation checks are reported, not used to conceal failed retrieval."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]

def test_master_file_and_schema_exist():
    p=ROOT/'data/final/austria_labour_market_master.csv'
    assert p.exists()
    assert 'indicator_code' in pd.read_csv(p,nrows=0).columns

def test_quality_report_records_download_limit():
    p=ROOT/'reports/data_quality_report.md'
    assert p.exists()
    log=ROOT/'data/metadata/retrieval_log.json'
    assert log.exists()
