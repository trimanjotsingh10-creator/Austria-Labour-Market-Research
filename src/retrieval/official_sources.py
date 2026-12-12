"""Retrieve the project’s non-Eurostat official pilot sources without overwriting raw files."""
from __future__ import annotations
import gzip, json, time
from datetime import datetime, timezone
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[2]
S= requests.Session();S.headers.update({'User-Agent':'AustriaLabourMarketResearch/1.0','Accept':'application/json,text/csv,*/*'})
STATS={
 'OGD_bevstandjbab2002_BevStand_2025':'data/raw/network_pilot/OGD_bevstandjbab2002_BevStand_2025.csv',
 'OGD_ake101_hvd_ogdonly_HVD_ETQUOTE_1':'data/raw/network_pilot/OGD_ake101_hvd_ogdonly_HVD_ETQUOTE_1.csv',
 'OGD_ake100_hvd_ogdonly_HVD_ALQUO_1':'data/raw/network_pilot/OGD_ake100_hvd_ogdonly_HVD_ALQUO_1.csv',
 'OGD_ake001j_AKEJ_1':'data/raw/network_pilot/OGD_ake001j_AKEJ_1.csv',
}
AMS={
 'cfe25c2336d833e7e053c630070a709e':('data/raw/network_pilot/ams_occupational_vacancies_1.csv.gz','data/raw/network_pilot/ams_occupational_vacancies_catalogue.json'),
 'cfe2ff7e9ad53c1ee053c630070ab129':('data/raw/ams/AL_Berufe_Nationalitaet_RGS.csv.gz','data/raw/network_pilot/ams_unemployed_by_occupation_catalogue.json'),
}
OECD_URL='https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_LF_WAP_Q,1.0/all?startPeriod=2024-Q4&endPeriod=2024-Q4&dimensionAtObservation=AllDimensions&format=csvfilewithlabels'

def target(rel):
 p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True);return p

def fetch_to(url,rel,compress=False):
 p=target(rel)
 if p.exists():return {'status':'already_present','path':rel,'url':url}
 tmp=p.with_name(p.name+'.part')
 try:
  with S.get(url,stream=True,timeout=(15,180)) as r:
   r.raise_for_status()
   with tmp.open('wb') as raw:
    if compress:
     with gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=1,mtime=0) as z:
      for chunk in r.iter_content(1024*1024):
       if chunk:z.write(chunk)
    else:
     for chunk in r.iter_content(1024*1024):
      if chunk:raw.write(chunk)
   tmp.replace(p)
   return {'status':'retrieved','path':rel,'url':r.url,'http_status':r.status_code,'stored_bytes':p.stat().st_size,'content_type':r.headers.get('Content-Type'),'lossless_gzip':compress}
 except Exception as exc:
  if tmp.exists():tmp.unlink()
  return {'status':'failed','path':rel,'url':url,'error':f'{type(exc).__name__}: {exc}'}

def main():
 out=[]
 for ds,rel in STATS.items():
  url=f'https://data.statistik.gv.at/data/{ds}.csv'
  out.append({'provider':'Statistik Austria','dataset_id':ds,**fetch_to(url,rel)})
 for ds,(rel,metarel) in AMS.items():
  api=f'https://www.data.gv.at/api/hub/search/datasets/{ds}'
  try:
   r=S.get(api,timeout=(15,60));r.raise_for_status();payload=r.content;mp=target(metarel)
   if not mp.exists():mp.write_bytes(payload)
   result=r.json()['result'];dist=(result.get('distributions') or [])[0];url=(dist.get('access_url') or [None])[0]
   if not url:raise ValueError('No published distribution access_url')
   saved=fetch_to(url,rel,compress=True)
   out.append({'provider':'AMS Austria','dataset_id':ds,'catalogue_url':api,'title':result.get('title'),**saved})
  except Exception as exc:out.append({'provider':'AMS Austria','dataset_id':ds,'catalogue_url':api,'status':'failed','error':f'{type(exc).__name__}: {exc}'})
 out.append({'provider':'OECD','dataset_id':'DSD_LFS@DF_IALFS_LF_WAP_Q, v1.0',**fetch_to(OECD_URL,'data/raw/network_pilot/oecd_lfs_participation_2024q4.csv')})
 p=ROOT/'data/metadata/retrieval_log_official_sources_2026-12-12.json'
 if p.exists():
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');p=p.with_name(p.stem+'_'+stamp+p.suffix)
 p.write_text(json.dumps({'retrieved_at':datetime.now(timezone.utc).isoformat(),'sources':out},indent=2),encoding='utf-8')
 for x in out:print(x.get('provider'),x.get('dataset_id'),x.get('status'))
 return 0 if all(x.get('status') in ('retrieved','already_present') for x in out) else 2
if __name__=='__main__':raise SystemExit(main())
