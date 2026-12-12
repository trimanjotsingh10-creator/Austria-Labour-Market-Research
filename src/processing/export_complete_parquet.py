"""Stream the complete CSV to Parquet without loading the file in memory."""
from pathlib import Path
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[2]
csv_path=ROOT/'data/final/austria_labour_market_complete_master.csv'
out=ROOT/'data/final/austria_labour_market_complete_master.parquet'
tmp=out.with_suffix('.parquet.tmp')
if tmp.exists(): tmp.unlink()
header=['country_code','country_name','year','period','region_code','region_name','indicator_code','indicator_name','indicator_category','value','unit','frequency','age_group','sex','economic_sector','occupation_code','occupation_name','education_level','classification_system','observation_type','source_provider','source_dataset_id','source_url','retrieval_date','observation_status','comparability_status','methodology_notes','nationality']
types={c:pa.string() for c in header};types['year']=pa.int64();types['value']=pa.float64()
reader=pacsv.open_csv(csv_path,read_options=pacsv.ReadOptions(block_size=4*1024*1024),convert_options=pacsv.ConvertOptions(column_types=types))
writer=None; rows=0
try:
 writer=pq.ParquetWriter(tmp,reader.schema,compression='zstd',compression_level=9,use_dictionary=True,write_statistics=True)
 for batch in reader:
  writer.write_batch(batch,row_group_size=100_000);rows+=batch.num_rows
  if rows%500_000<batch.num_rows: print('rows',rows,flush=True)
finally:
 if writer:writer.close()
if rows==0:raise RuntimeError('No rows read')
tmp.replace(out)
meta=pq.ParquetFile(out).metadata
print({'rows':meta.num_rows,'row_groups':meta.num_row_groups,'bytes':out.stat().st_size,'schema':str(pq.read_schema(out))})
