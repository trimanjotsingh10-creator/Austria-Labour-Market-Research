"""Build a source-approved master subset without changing the original master. WIFO data are omitted from this public workflow."""
from __future__ import annotations
import csv, gzip, hashlib, json, re
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'data/final/austria_labour_market_complete_master.csv'
BASE=ROOT/'data/final/austria_labour_market_master.csv'
RAW=ROOT/'data/raw/eurostat'
AMS_UNEMP='cfe2ff7e9ad53c1ee053c630070ab129'
AMS_VAC='cfe25c2336d833e7e053c630070a709e'
COLS=['country_code','country_name','year','period','region_code','region_name','indicator_code','indicator_name','indicator_category','value','unit','frequency','age_group','sex','economic_sector','occupation_code','occupation_name','education_level','classification_system','observation_type','source_provider','source_dataset_id','source_url','retrieval_date','observation_status','comparability_status','methodology_notes','nationality']
COUNTRY={'AT':'Austria','DE':'Germany','CH':'Switzerland','EU27_2020':'EU-27','AUT':'Austria','DEU':'Germany','CHE':'Switzerland'}
RUN_DATE='2026-12-12'
LOGS={}
for p in [ROOT/'data/metadata/retrieval_log_official_sources_2026-12-12.json',ROOT/'data/metadata/additional_retrieval_log_2026-12-12.json']:
 if p.exists():
  doc=json.loads(p.read_text()); recs=doc if isinstance(doc,list) else doc.get('records',[])
  for x in recs:
   LOGS[x.get('dataset_id','')]=x
for ds,raw in [('proj_23np','proj_23np_population_projections.json'),('isoc_sk_dskl_i21','isoc_sk_dskl_i21_selected.json')]:
 p=RAW/raw
 if p.exists() and ds not in LOGS:
  LOGS[ds]={'source_url':'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'+ds,'dataset_id':ds}

def blank(**kw):
 x={c:'' for c in COLS}; x.update(kw); return x

def comparability(provider):
 if provider in ('Eurostat','OECD'):
  return 'Within-source comparable'
 if provider in ('AMS','AMS Austria'):
  return 'Source-specific'
 return 'Source-specific definition retained; cross-source comparability requires review.'

def labelmap(dim):
 c=dim.get('category',{});ix=c.get('index',{});labs=c.get('label',{})
 if isinstance(ix,dict):return {int(v):(k,labs.get(k,k)) for k,v in ix.items()}
 return {i:(k,labs.get(k,k)) for i,k in enumerate(ix)}

def parse_yr(s):
 s=str(s)
 m=re.search(r'(19|20)\d{2}',s)
 if not m:return '',s,''
 y=int(m.group(0)); q=re.search(r'Q([1-4])|([1-4])Q',s,re.I); mo=re.search(r'M(0?[1-9]|1[0-2])',s,re.I)
 return y,s,'Q' if q else ('M' if mo else 'A')

def json_education(row):
 if row.get('education_level'):return row['education_level']
 if row.get('indicator_code')!='educational_attainment':return ''
 try:
  notes=json.loads(row.get('methodology_notes') or '{}')
  for k,v in notes.get('source_dimensions',{}).items():
   if 'isced' in k.lower() or k.lower() in ('isced11','isced97'):
    return v.get('label') or v.get('code','')
 except Exception:pass
 return ''

def json_rows(ds):
 p=RAW/('proj_23np_population_projections.json' if ds=='proj_23np' else ds+'_selected.json')
 if not p.exists():return []
 d=json.loads(p.read_text()); ids=d['id']; sizes=d['size']; dims=d['dimension']; maps={k:labelmap(dims[k]) for k in ids}
 vals=d.get('value',{}); items=((int(k),v) for k,v in vals.items()) if isinstance(vals,dict) else enumerate(vals)
 log=LOGS.get(ds,{}); url=log.get('source_url','')
 out=[]
 specs={
  'proj_23np':('population_projection','Population projection by age group','demographics','persons','Projection','projected'),
  'nama_10_a64':('gross_value_added_sector','Gross value added by NACE activity','economic','million chain-linked 2020 euros','Historical observation','observed'),
  'nama_10_a64_e':('sector_employment','Employment by NACE activity (domestic concept)','labour_market','thousand persons','Historical observation','observed'),
  'nama_10_lp_ulc':('','National accounts productivity and compensation measures','economic','source-defined','Historical observation','observed'),
  'trng_lfse_01':('adult_learning_participation','Participation in education and training, ages 25–64','education_skills','percent','Historical observation','observed'),
  'isoc_sk_dskl_i21':('','Individuals by digital skills indicator','education_skills','percent of individuals','Historical observation','observed'),
  'migr_imm1ctz':('immigration','Immigration by age group, total citizenship and sex','demographics','persons','Historical observation','observed'),
  'migr_emi1ctz':('emigration','Emigration by age group, total citizenship and sex','demographics','persons','Historical observation','observed'),
 }
 code,name,category,default_unit,obstype,status_default=specs[ds]
 for offset,val in items:
  if val is None:continue
  n=offset; coords=[0]*len(sizes)
  for i in range(len(sizes)-1,-1,-1):
   if not sizes[i]: break
   coords[i]=n%sizes[i];n//=sizes[i]
  cd={ids[i]:maps[ids[i]].get(coords[i],('',''))[0] for i in range(len(ids))}
  lb={ids[i]:maps[ids[i]].get(coords[i],('',''))[1] for i in range(len(ids))}
  geo=cd.get('geo',''); y,per,freq=parse_yr(cd.get('time',''))
  if ds=='nama_10_lp_ulc':
   ai=cd.get('na_item','')
   if ai=='D1_SAL_PER':ci='compensation_per_employee'; nm='Compensation of employees per person'; cat='economic'; un=lb.get('unit','')
   elif ai=='RLPR_PER':ci='real_labour_productivity_index'; nm='Real labour productivity per person (index)'; cat='economic'; un='index, 2020=100'
   else:continue
  elif ds=='isoc_sk_dskl_i21':
   ci='digital_skills_'+cd.get('indic_is','').lower(); nm=lb.get('indic_is',cd.get('indic_is','')); cat='education_skills';un=lb.get('unit',default_unit)
  else:ci=code;nm=name;cat=category;un=default_unit
  if ds=='nama_10_a64':
   un='million chain-linked 2020 euros'; cls='NACE Rev. 2'
  elif ds=='nama_10_a64_e':un='thousand persons';cls='NACE Rev. 2'
  else:cls=('NACE Rev. 2' if 'nace_r2' in cd else ('ISCED 2011' if 'isced11' in cd else ('Digital Skills Indicator 2.0' if ds=='isoc_sk_dskl_i21' else '')))
  status=''
  flags=d.get('status',{})
  if isinstance(flags,dict):status=flags.get(str(offset),'')
  elif isinstance(flags,list) and offset<len(flags):status=flags[offset] or ''
  method={'source_dimensions':{k:{'code':cd[k],'label':lb[k]} for k in cd if k not in ('geo','time')},'source_flag':status}
  if ds=='proj_23np':method['projection_scenario']='BSL: Baseline projections; projected series, not a historical observation.'
  record=blank(country_code=geo,country_name=COUNTRY.get(geo,lb.get('geo',geo)),year=y,period=per,indicator_code=ci,indicator_name=nm,indicator_category=cat,value=val,unit=un,frequency=cd.get('freq',freq),age_group=cd.get('age',''),sex=cd.get('sex',''),economic_sector=cd.get('nace_r2',''),education_level=lb.get('isced11',''),classification_system=cls,observation_type=('Projection' if ds=='proj_23np' else ('Estimate' if status.lower()=='e' else obstype)),source_provider='Eurostat',source_dataset_id=ds,source_url=url,retrieval_date=RUN_DATE,observation_status=('projected' if ds=='proj_23np' else (status or status_default)),comparability_status=comparability('Eurostat'),methodology_notes=json.dumps(method,ensure_ascii=False,separators=(',',':')))
  out.append(record)
 return out

def make_ams(x, source='unemployment'):
 dt=x.get('Datum',''); y=int(dt[:4]) if len(dt)>=4 and dt[:4].isdigit() else ''
 unemp=source=='unemployment'; ds=AMS_UNEMP if unemp else AMS_VAC
 return blank(country_code='AT',country_name='Austria',year=y,period=dt,region_code=x.get('RGSCode',''),region_name=x.get('RGSName',''),indicator_code='registered_unemployed_stock' if unemp else 'registered_vacancies_stock',indicator_name='Unemployed' if unemp else 'Registered vacancies, stock',indicator_category='labour_market' if unemp else 'occupational_shortages',value=x.get('BESTAND',x.get('Bestand','')),unit='persons' if unemp else 'vacancies',frequency='M',sex=x.get('Geschlecht',''),economic_sector=x.get('Berufssektor',''),occupation_code=x.get('Berufs4Steller',''),occupation_name=x.get('Berufs4StellerBez',''),classification_system='AMS4',observation_type='Observed',source_provider='AMS',source_dataset_id=ds,source_url='https://ams.at',retrieval_date=RUN_DATE,observation_status='observed',comparability_status=comparability('AMS'),methodology_notes='',nationality=x.get('Nationalitaet',''))

def oecd_extended_rows():
 p=ROOT/'data/raw/network_pilot/oecd_lfs_participation_2015q1_2025q4.csv'
 if not p.exists():return []
 geo={'AUT':'AT','DEU':'DE','CHE':'CH'}; names={'AT':'Austria','DE':'Germany','CH':'Switzerland'}
 url='https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_LF_WAP_Q,1.0/all?startPeriod=2015-Q1&endPeriod=2025-Q4&dimensionAtObservation=AllDimensions&format=csvfilewithlabels'
 out=[]
 with p.open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f):
   if x.get('REF_AREA') not in geo or x.get('TIME_PERIOD')=='2024-Q4' or not x.get('OBS_VALUE','').strip():continue
   per=x['TIME_PERIOD']
   if re.fullmatch(r'(19|20)\d{2}',per):year=int(per);freq='A'
   elif re.fullmatch(r'(19|20)\d{2}-Q[1-4]',per):year=int(per[:4]);freq='Q'
   else:continue
   notes={k:v for k,v in x.items() if k not in ('REF_AREA','Reference area','TIME_PERIOD','Time period','OBS_VALUE','Observation value','OBS_STATUS','Observation status') and v}
   out.append(blank(country_code=geo[x['REF_AREA']],country_name=names[geo[x['REF_AREA']]],year=year,period=per,indicator_code='labour_force_participation_rate',indicator_name=x.get('Measure','Labour force participation rate'),indicator_category='labour_market',value=x['OBS_VALUE'],unit=x.get('Unit of measure','source-defined'),frequency=x.get('FREQ',freq),age_group=x.get('AGE',''),sex=x.get('SEX',''),observation_type='Historical observation',source_provider='OECD',source_dataset_id='DSD_LFS@DF_IALFS_LF_WAP_Q',source_url=url,retrieval_date=RUN_DATE,observation_status=x.get('OBS_STATUS','observed') or 'observed',comparability_status=comparability('OECD'),methodology_notes=json.dumps(notes,ensure_ascii=False,separators=(',',':'))))
 return out

def main():
 if OUT.exists():raise SystemExit(f'Refusing to overwrite existing output: {OUT}')
 added=[]
 for ds in ['proj_23np','nama_10_a64','nama_10_a64_e','nama_10_lp_ulc','trng_lfse_01','isoc_sk_dskl_i21','migr_imm1ctz','migr_emi1ctz']:
  added.extend(json_rows(ds))
 added.extend(oecd_extended_rows())
 print('new official source rows before derivation',len(added),flush=True)
 # Replace the 2025-only expansion of AMS unemployment with every valid raw stock observation.
 ams_unemp_count=0; ams_vac_2026_count=0
 with gzip.open(ROOT/'data/raw/ams/AL_Berufe_Nationalitaet_RGS.csv.gz','rt',encoding='latin-1',newline='') as f:
  for x in csv.DictReader(f,delimiter=';'):
   if x.get('Datum','')[:4].isdigit() and x.get('BESTAND','').strip()!='':ams_unemp_count+=1
 # Raw vacancy series is retained; add only months outside the original 2019-2025 master period.
 with gzip.open(ROOT/'data/raw/network_pilot/ams_occupational_vacancies_1.csv.gz','rt',encoding='latin-1',newline='') as f:
  for x in csv.DictReader(f,delimiter=';'):
   if x.get('Datum','')[:4]=='2026' and x.get('Bestand','').strip()!='':ams_vac_2026_count+=1
 print('AMS unemployment rows',ams_unemp_count,'AMS 2026 vacancy rows',ams_vac_2026_count,flush=True)
 # Existing population observations are the calculation base for historic dependency ratios.
 # Projection ratios and annualized population growth use only matching projection cells.
 hist={};proj={}
 for r in added:
  if r['source_dataset_id']=='proj_23np' and r['age_group'] in ('Y15-64','Y_GE65'):
   proj[(r['country_code'],r['year'],r['age_group'])]=float(r['value'])
 for r in added:
  if r['source_dataset_id']=='proj_23np' and r['age_group']=='Y_GE65':
   den=proj.get((r['country_code'],r['year'],'Y15-64'))
   if den:
    added.append(blank(country_code=r['country_code'],country_name=r['country_name'],year=r['year'],period=r['period'],indicator_code='old_age_dependency_ratio_projection',indicator_name='Projected old-age dependency ratio (65+ / 15–64)',indicator_category='demographics',value=round(float(r['value'])/den*100,8),unit='persons aged 65+ per 100 working-age persons',frequency='A',age_group='65+ / 15–64',observation_type='Projection',source_provider='Eurostat',source_dataset_id='proj_23np',source_url=r['source_url'],retrieval_date=RUN_DATE,observation_status='projected',comparability_status=comparability('Eurostat'),methodology_notes='Derived as projected population aged 65+ divided by projected population aged 15–64, multiplied by 100; same BSL scenario and year.'))
 # Projected annualized growth in 15-64 population over projection intervals.
 for geo in sorted({k[0] for k in proj}):
  ys=sorted(y for g,y,a in proj if g==geo and a=='Y15-64')
  for y0,y1 in zip(ys,ys[1:]):
   a=proj[(geo,y0,'Y15-64')];b=proj[(geo,y1,'Y15-64')]
   if a>0 and b>0:
    src=next(r for r in added if r['source_dataset_id']=='proj_23np' and r['country_code']==geo and r['year']==y1 and r['age_group']=='Y15-64')
    added.append(blank(country_code=geo,country_name=COUNTRY[geo],year=y1,period=f'{y0}-{y1}',indicator_code='working_age_population_growth_projection_annualized',indicator_name='Projected annualized working-age population growth, ages 15–64',indicator_category='demographics',value=round(((b/a)**(1/(y1-y0))-1)*100,8),unit='percent per year, annualized over interval',frequency='A',age_group='Y15-64',observation_type='Projection',source_provider='Eurostat',source_dataset_id='proj_23np',source_url=src['source_url'],retrieval_date=RUN_DATE,observation_status='projected',comparability_status=comparability('Eurostat'),methodology_notes=f'Annualized CAGR from projected {y0} to {y1}: ((population_{y1}/population_{y0})^(1/{y1-y0}) - 1) × 100; BSL scenario only.'))
 # Historic ratios derived only from same Eurostat population table and exact denominator age group.
 with open(BASE,encoding='utf-8',newline='') as f:
  for r in csv.DictReader(f):
   if r.get('indicator_code')=='population' and r.get('sex')=='T' and r.get('country_code'):
    try:v=float(r['value'])
    except Exception:continue
    hist[(r['country_code'],int(r['year']),r.get('age_group',''))]=v
 for (geo,y,age),num in list(hist.items()):
  if age!='Y_GE65':continue
  den=hist.get((geo,y,'Y15-64'))
  if den:
   added.append(blank(country_code=geo,country_name=COUNTRY.get(geo,geo),year=y,period=str(y),indicator_code='old_age_dependency_ratio',indicator_name='Old-age dependency ratio (65+ / 15–64)',indicator_category='demographics',value=round(num/den*100,8),unit='persons aged 65+ per 100 working-age persons',frequency='A',age_group='65+ / 15–64',sex='T',observation_type='Estimate',source_provider='Eurostat',source_dataset_id='demo_pjanbroad',source_url=LOGS.get('demo_pjanbroad',{}).get('source_url',''),retrieval_date=RUN_DATE,observation_status='derived',comparability_status=comparability('Eurostat'),methodology_notes='Derived as population aged 65+ divided by population aged 15–64, multiplied by 100; identical country, year and source table.'))
 # Derived sector employment shares, value-added shares and real value-added per worker.
 sector_rows={}; total_rows={}
 for r in added:
  if r['source_dataset_id'] not in ('nama_10_a64','nama_10_a64_e'):continue
  if r['economic_sector'] not in ('A','B-E','F','G-I','J','K','L','M_N','O-Q','R-U','TOTAL'):continue
  key=(r['source_dataset_id'],r['country_code'],r['period'],r['economic_sector'])
  try:v=float(r['value'])
  except Exception:continue
  if r['economic_sector']=='TOTAL':total_rows[(r['source_dataset_id'],r['country_code'],r['period'])]=r
  else:sector_rows[key]=r
 for (ds,geo,per,sec),r in list(sector_rows.items()):
  total=total_rows.get((ds,geo,per))
  if not total:continue
  try:den=float(total['value']);num=float(r['value'])
  except Exception:continue
  if den==0:continue
  isemp=ds=='nama_10_a64_e'
  code='sector_employment_share' if isemp else 'sector_value_added_share'
  added.append(blank(country_code=geo,country_name=r['country_name'],year=r['year'],period=per,indicator_code=code,indicator_name=('Employment share by NACE activity' if isemp else 'Gross value-added share by NACE activity'),indicator_category='labour_market' if isemp else 'economic',value=round(num/den*100,8),unit='percent of total',frequency=r['frequency'],economic_sector=sec,classification_system='NACE Rev. 2',observation_type='Estimate',source_provider='Derived from Eurostat',source_dataset_id=ds,source_url=r['source_url'],retrieval_date=RUN_DATE,observation_status='derived',comparability_status='Derived within the same country, year, NACE Rev. 2 table and unit; broader comparisons require definition review.',methodology_notes=f'Derived as NACE {sec} value divided by same-period TOTAL ({den}) × 100.'))
 # Productivity uses real GVA and domestic employment in exactly matching NACE category and period.
 gva={}; emp={}
 for r in added:
  try:v=float(r['value'])
  except Exception:continue
  if r['indicator_code']=='gross_value_added_sector':gva[(r['country_code'],r['period'],r['economic_sector'])]=r
  elif r['indicator_code']=='sector_employment':emp[(r['country_code'],r['period'],r['economic_sector'])]=r
 for key,gr in list(gva.items()):
  er=emp.get(key)
  if not er:continue
  gv=float(gr['value']);workers=float(er['value'])
  if workers<=0:continue
  added.append(blank(country_code=gr['country_code'],country_name=gr['country_name'],year=gr['year'],period=gr['period'],indicator_code='real_gva_per_employed_person',indicator_name='Real gross value added per employed person by NACE activity',indicator_category='economic',value=round(gv/workers,8),unit='thousand chain-linked 2020 euros per employed person',frequency=gr['frequency'],economic_sector=gr['economic_sector'],classification_system='NACE Rev. 2',observation_type='Estimate',source_provider='Derived from Eurostat',source_dataset_id='nama_10_a64 + nama_10_a64_e',source_url=gr['source_url']+' | '+er['source_url'],retrieval_date=RUN_DATE,observation_status='derived',comparability_status='Derived from same-country, same-period NACE Rev. 2 real GVA and domestic employment; productivity concept is GVA per employed person, not per hour.',methodology_notes='Formula: million chain-linked 2020 euros ÷ thousand employed persons = thousand chain-linked 2020 euros per employed person. No interpolation.'))
 # Build new target file atomically; the original master remains read-only and untouched.
 tmp=OUT.with_suffix('.csv.tmp')
 if tmp.exists():tmp.unlink()
 count=0; by_provider={}; by_code={}; countries=set(); years=set(); projection_count=0; missing_values=0
 with tmp.open('w',encoding='utf-8',newline='',buffering=1024*1024) as f:
  w=csv.DictWriter(f,fieldnames=COLS,extrasaction='ignore',lineterminator='\n');w.writeheader()
  with BASE.open(encoding='utf-8',newline='') as inp:
   for r in csv.DictReader(inp):
    if r.get('source_dataset_id')==AMS_UNEMP and r.get('indicator_code')=='registered_unemployed_stock':continue
    r['education_level']=json_education(r);r['nationality']=''
    r['comparability_status']=comparability(r.get('source_provider',''))
    if r.get('source_provider')=='AMS Austria':
     r['source_provider']='AMS';r['source_url']='https://ams.at';r['classification_system']='AMS4'
    for c in COLS:
     r.setdefault(c,'')
    w.writerow(r);count+=1
    by_provider[r['source_provider']]=by_provider.get(r['source_provider'],0)+1;by_code[r['indicator_code']]=by_code.get(r['indicator_code'],0)+1
    countries.add(r['country_code']);
    if r['year']:years.add(int(r['year']))
  # Stream the two large AMS raw files to keep peak memory and temporary disk use low.
  with gzip.open(ROOT/'data/raw/ams/AL_Berufe_Nationalitaet_RGS.csv.gz','rt',encoding='latin-1',newline='') as src:
   for x in csv.DictReader(src,delimiter=';'):
    if not x.get('Datum','')[:4].isdigit() or x.get('BESTAND','').strip()=='':continue
    r=make_ams(x,'unemployment');w.writerow(r);count+=1
    by_provider[r['source_provider']]=by_provider.get(r['source_provider'],0)+1;by_code[r['indicator_code']]=by_code.get(r['indicator_code'],0)+1
    countries.add(r['country_code']);years.add(int(r['year']))
  with gzip.open(ROOT/'data/raw/network_pilot/ams_occupational_vacancies_1.csv.gz','rt',encoding='latin-1',newline='') as src:
   for x in csv.DictReader(src,delimiter=';'):
    if x.get('Datum','')[:4]!='2026' or x.get('Bestand','').strip()=='':continue
    r=make_ams(x,'vacancy');w.writerow(r);count+=1
    by_provider[r['source_provider']]=by_provider.get(r['source_provider'],0)+1;by_code[r['indicator_code']]=by_code.get(r['indicator_code'],0)+1
    countries.add(r['country_code']);years.add(int(r['year']))
  for r in added:
   w.writerow(r);count+=1;by_provider[r['source_provider']]=by_provider.get(r['source_provider'],0)+1;by_code[r['indicator_code']]=by_code.get(r['indicator_code'],0)+1
   countries.add(r['country_code']);
   if r['year']!='':years.add(int(r['year']))
   if r['observation_type']=='Projection':projection_count+=1
   if r['value'] in ('',None):missing_values+=1
 tmp.replace(OUT)
 summary={'output':str(OUT.relative_to(ROOT)),'columns':COLS,'records':count,'indicators':len(by_code),'indicator_counts':dict(sorted(by_code.items())),'country_codes':sorted(countries),'year_min':min(years),'year_max':max(years),'providers':dict(sorted(by_provider.items())),'projection_records':projection_count,'source_missing_numeric_values_not_written':missing_values,'ams_unemployment_records_full_raw':ams_unemp_count,'ams_2026_vacancy_records_appended':ams_vac_2026_count,'additional_source_rows_including_derived':len(added),'csv_bytes':OUT.stat().st_size}
 (ROOT/'data/metadata/complete_master_build_summary_2026-12-12.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
