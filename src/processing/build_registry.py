import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
log=ROOT/'data/metadata/retrieval_log.json'
cols=['provider','dataset_id','source_url','geographical_coverage','year_coverage','retrieval_date','status','limitations']
rows=[]
if log.exists():
 for x in json.loads(log.read_text()):
  rows.append({'provider':x.get('provider'),'dataset_id':x.get('dataset_id'),'source_url':x.get('url',x.get('source_url')),'geographical_coverage':x.get('geographical_coverage'),'year_coverage':x.get('year_coverage_requested'),'retrieval_date':x.get('retrieval_date'),'status':x.get('status'),'limitations':x.get('error','')})
for p in [ROOT/'data/metadata/data_source_registry.csv',ROOT/'documentation/data_source_registry.csv']:
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
(ROOT/'data/final/data_dictionary.csv').write_bytes((ROOT/'documentation/data_dictionary.csv').read_bytes())
