"""Create supplemental source inventory and retrieval metadata for the complete master."""
from pathlib import Path
import csv,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
FINAL=ROOT/'data/final/austria_labour_market_complete_master.csv'
OUT_REG=ROOT/'data/final/austria_labour_market_complete_master_source_registry.csv'
OUT_LOG=ROOT/'data/metadata/complete_master_retrieval_log_2026-12-12.json'
OUT_INV=ROOT/'data/metadata/complete_master_raw_dataset_inventory.csv'
records=[]
for fp in [ROOT/'data/metadata/retrieval_log_official_sources_2026-12-12.json']:
 d=json.loads(fp.read_text());records.extend(d if isinstance(d,list) else d.get('records',[]))
p=ROOT/'data/metadata/additional_retrieval_log_2026-12-12.json'
if p.exists():records.extend(json.loads(p.read_text()))
oecd_extended=ROOT/'data/metadata/oecd_extended_retrieval_log_2026-12-12.json'
if oecd_extended.exists():records.append(json.loads(oecd_extended.read_text()))
# Projection response was retrieved separately and is retained byte-for-byte.
proj=ROOT/'data/raw/eurostat/proj_23np_population_projections.json'
if proj.exists():
 import json as _json
 raw=_json.loads(proj.read_text()); vals=raw.get('value',{}); n=len(vals) if isinstance(vals,dict) else sum(v is not None for v in vals)
 records.append({'provider':'Eurostat','dataset_id':'proj_23np','source_url':'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/proj_23np?lang=en&freq=A&projection=BSL&sex=T&unit=PER&age=Y_LT15&age=Y15-64&age=Y_GE65&geo=AT&geo=DE&geo=CH&geo=EU27_2020&time=2025&time=2030&time=2040&time=2050&time=2060&time=2070','retrieval_date':'2026-12-12','http_status':200,'status':'retrieved','raw_path':'data/raw/eurostat/proj_23np_population_projections.json','stored_bytes':proj.stat().st_size,'stored_sha256':hashlib.sha256(proj.read_bytes()).hexdigest(),'non_missing_cells':n,'notes':'Eurostat BSL population projections; 72 source observations.'})
# Scan final output once for source counts and the exact source IDs/URLs in the delivered rows.
counts={}; source_meta={}; providers={}
with FINAL.open(encoding='utf-8',newline='') as f:
 for r in csv.DictReader(f):
  if r.get('source_provider')=='WIFO': continue
  ds=r['source_dataset_id'];counts[ds]=counts.get(ds,0)+1
  if ds not in source_meta:source_meta[ds]=(r['source_provider'],r['source_url'])
  providers[r['source_provider']]=providers.get(r['source_provider'],0)+1
# Inventory registry includes successful raw pulls that were excluded, with reason where known.
byid={str(x.get('dataset_id','')):x for x in records if x.get('dataset_id')}
oecd_versioned='DSD_LFS@DF_IALFS_LF_WAP_Q, v1.0'
oecd_master_id='DSD_LFS@DF_IALFS_LF_WAP_Q'
if oecd_versioned in byid:
 x=byid.pop(oecd_versioned);x['dataset_id']=oecd_master_id
 x['notes']=(x.get('notes','')+' Master column uses the table ID without the API version suffix; the exact version remains in the retrieval log.').strip()
 byid[oecd_master_id]=x
for ds,(prov,url) in source_meta.items():
 if ds not in byid:
  if ds=='nama_10_a64 + nama_10_a64_e':
   byid[ds]={'provider':'Derived from Eurostat','dataset_id':ds,'source_url':url,'retrieval_date':'2026-12-12','status':'derived from compatible official series','raw_path':'data/raw/eurostat/nama_10_a64_selected.json; data/raw/eurostat/nama_10_a64_e_selected.json','notes':'Formula: real gross value added (million chain-linked 2020 EUR) / domestic employed persons (thousand) = thousand 2020 EUR per person.'}
  else:
   byid[ds]={'provider':prov,'dataset_id':ds,'source_url':url,'retrieval_date':'2026-12-12','status':'in master; source listed in existing project registry','raw_path':'','notes':''}
rows=[]
for ds,x in sorted(byid.items()):
 direct=counts.get(ds,0)
 # the Eurostat population table also supports 44 derived historical ratios; projections source supports derived rows too.
 if ds=='demo_pjanbroad':direct=counts.get(ds,0)+counts.get('old_age_dependency_ratio',0)
 if ds=='proj_23np':direct=counts.get(ds,0)+counts.get('old_age_dependency_ratio_projection',0)+counts.get('working_age_population_growth_projection_annualized',0)
 status=x.get('status','retrieved')
 notes=x.get('notes','')
 if ds=='OGD_ake001j_AKEJ_1':
  status='retrieved; excluded from master pending definition review';notes='22-row source file preserved; value definition and dimensions remain unresolved.'
 if ds=='DSD_LFS@DF_IALFS_LF_WAP_Q, v1.0':dsurl=x.get('source_url') or x.get('url') or ''
 else:dsurl=x.get('source_url') or x.get('url') or ''
 rows.append({'source_provider':x.get('provider',''),'source_dataset_id':ds,'source_url':dsurl,'raw_path':x.get('raw_path',''),'retrieval_date':x.get('retrieval_date','2026-12-12'),'http_status':x.get('http_status',''),'retrieval_status':status,'master_record_count':direct,'stored_bytes':x.get('stored_bytes',''),'sha256':x.get('stored_sha256',''),'notes':notes})
fields=list(rows[0]) if rows else ['source_provider','source_dataset_id','source_url','raw_path','retrieval_date','http_status','retrieval_status','master_record_count','stored_bytes','sha256','notes']
with OUT_REG.open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
# Retrieval log: keep original retrieval records and attach master counts without mutating historic logs.
for x in records:
 ds=str(x.get('dataset_id',''));x['master_record_count']=counts.get(ds,0)
 if x.get('dataset_id')=='DSD_LFS@DF_IALFS_LF_WAP_Q, v1.0':
  if str(x.get('raw_path','')).endswith('oecd_lfs_participation_2024q4.csv'):x['master_record_count']=108
  elif str(x.get('raw_path','')).endswith('oecd_lfs_participation_2015q1_2025q4.csv'):x['master_record_count']=5814
 if ds=='cfe2ff7e9ad53c1ee053c630070ab129':x['notes']=(x.get('notes','')+' Full raw 2019–2026 observations integrated into complete master.').strip()
 if ds=='cfe25c2336d833e7e053c630070a709e':x['notes']=(x.get('notes','')+' Retained 2026 monthly observations added; 2019–2025 were already in the original master.').strip()
OUT_LOG.write_text(json.dumps({'retrieved_at':'2026-12-12','records':records,'master_provider_counts':providers},indent=2,ensure_ascii=False),encoding='utf-8')
# File-by-file raw inventory makes partial and support artifacts visible in the audit.
log_by_path={x.get('raw_path',''):x for x in records if x.get('raw_path')}
with OUT_INV.open('w',encoding='utf-8',newline='') as f:
 fields=['raw_path','file_type','size_bytes','retrieval_status','dataset_id','source_provider','master_record_count','audit_notes']
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for fp in sorted((ROOT/'data/raw').rglob('*')):
  if not fp.is_file():continue
  rel=str(fp.relative_to(ROOT));x=log_by_path.get(rel,{})
  typ=fp.suffix.lower().lstrip('.') or 'file'
  status=x.get('status','support, catalogue or prior-pilot file')
  notes=x.get('notes','')
  if 'partial' in fp.name:status='partial/truncated; not used as observation input'
  elif fp.suffix.lower() in ('.html','.js'):status='source catalogue/API discovery material; not an observation dataset'
  elif rel.endswith('OGD_ake001j_AKEJ_1.csv'):status='retrieved; excluded pending definition review';notes='Definition ambiguity is documented in the project source registry.'
  elif rel.startswith('data/raw/network_pilot_2026-12-12/') and fp.suffix.lower()=='.json':status='pilot response; overlapping observations superseded by broader selected source response'
  w.writerow({'raw_path':rel,'file_type':typ,'size_bytes':fp.stat().st_size,'retrieval_status':status,'dataset_id':x.get('dataset_id',''),'source_provider':x.get('provider',''),'master_record_count':counts.get(str(x.get('dataset_id','')),0),'audit_notes':notes})
print('registry_rows',len(rows),'raw_inventory_files',sum(1 for x in (ROOT/'data/raw').rglob('*') if x.is_file()),'providers',providers)
