"""Artifact checks for the completed collection and integration run."""
import csv
import json
import unittest
from pathlib import Path
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[1]
EXPECTED_COLUMNS=['country_code','country_name','year','period','indicator_code','indicator_name','indicator_category','value','unit','frequency','age_group','sex','economic_sector','occupation_code','occupation_name','region_code','region_name','classification_system','observation_type','source_provider','source_dataset_id','source_url','retrieval_date','observation_status','methodology_notes']
class PipelineArtifacts(unittest.TestCase):
    def test_master_schema_and_record_count(self):
        p=ROOT/'data/final/austria_labour_market_master.csv'
        self.assertTrue(p.exists())
        with p.open(encoding='utf-8',newline='') as f:
            r=csv.reader(f)
            self.assertEqual(next(r),EXPECTED_COLUMNS)
            records=sum(1 for _ in r)
        counts=json.loads((ROOT/'data/metadata/integration_row_counts_2026-12-12.json').read_text())
        self.assertEqual(records,counts['master'])
        self.assertGreater(records,1_000_000)
    def test_parquet_matches_master(self):
        parquet=ROOT/'data/final/austria_labour_market_master.parquet'
        self.assertTrue(parquet.exists())
        meta=pq.ParquetFile(parquet).metadata
        counts=json.loads((ROOT/'data/metadata/integration_row_counts_2026-12-12.json').read_text())
        self.assertEqual(meta.num_rows,counts['master'])
        self.assertEqual(meta.schema.to_arrow_schema().names,EXPECTED_COLUMNS)
    def test_quality_report_has_no_failed_checks(self):
        p=ROOT/'data/final/data_quality_report.csv'
        self.assertTrue(p.exists())
        with p.open(encoding='utf-8',newline='') as f:
            checks=list(csv.DictReader(f))
        self.assertTrue(checks)
        self.assertFalse([x for x in checks if x['status']=='FAIL'])
        self.assertTrue((ROOT/'reports/data_quality_report.md').exists())
    def test_successful_retrieval_log_and_registry(self):
        log=json.loads((ROOT/'data/metadata/retrieval_log_2026-12-12.json').read_text())
        self.assertTrue(log)
        self.assertTrue(all(x['status']=='retrieved' for x in log))
        with (ROOT/'data/final/data_source_registry.csv').open(encoding='utf-8',newline='') as f:
            registry=list(csv.DictReader(f))
        self.assertGreaterEqual(len(registry),12)
    def test_supporting_tables_exist(self):
        for name in ['demographic_indicators.csv','labour_market_indicators.csv','occupational_shortages.csv','education_skills_indicators.csv','economic_indicators.csv','data_source_registry.csv','data_quality_report.csv','data_dictionary.csv']:
            self.assertTrue((ROOT/'data/final'/name).exists(),name)
if __name__=='__main__':unittest.main()
