"""Stream official pilot/full-collection inputs into the required long master schema."""
from __future__ import annotations
import csv, gzip, json, re, shutil
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
COLS=['country_code','country_name','year','period','indicator_code','indicator_name','indicator_category','value','unit','frequency','age_group','sex','economic_sector','occupation_code','occupation_name','region_code','region_name','classification_system','observation_type','source_provider','source_dataset_id','source_url','retrieval_date','observation_status','methodology_notes']
CATEGORY_FILES={
 'demographics':'demographic_indicators.csv',
 'labour_market':'labour_market_indicators.csv',
 'occupational_shortages':'occupational_shortages.csv',
 'education_skills':'education_skills_indicators.csv',
 'economic':'economic_indicators.csv',
}
CATEGORY_COLS={
 'demographics':['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','region_code','region_name','observation_type','source_provider','source_dataset_id','source_url'],
 'labour_market':['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','economic_sector','region_code','region_name','observation_type','source_provider','source_dataset_id','source_url'],
 'occupational_shortages':['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','sex','economic_sector','occupation_code','occupation_name','region_code','region_name','classification_system','observation_type','source_provider','source_dataset_id','source_url'],
 'education_skills':['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','classification_system','observation_type','source_provider','source_dataset_id','source_url','methodology_notes'],
 'economic':['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','economic_sector','classification_system','observation_type','source_provider','source_dataset_id','source_url','methodology_notes'],
}
COUNTRY={'AT':'Austria','DE':'Germany','CH':'Switzerland','EU27_2020':'EU-27','AUT':'Austria','DEU':'Germany','CHE':'Switzerland'}
META={
 'demo_pjanbroad':('population','Population on 1 January by broad age group and sex','demographics','persons'),
 'une_rt_a':('unemployment_rate','Unemployment by sex and age','labour_market','source-defined percentage of labour force'),
 'lfsi_emp_a':('','Employment and labour force by sex and age','labour_market','source-defined'),
 'jvs_a_rate_r2':('job_vacancy_rate','Job vacancy rate by NACE Rev. 2 activity','occupational_shortages','percent (rate; source unit dimension retained in notes)'),
 'edat_lfse_03':('educational_attainment','Population in private households by educational attainment level','education_skills','source-defined percentage'),
 'nama_10_gdp':('gdp','Gross domestic product (GDP) and main components','economic','source-defined'),
}
RUN_COUNTS={k:0 for k in ['master',*CATEGORY_FILES.keys()]}
RETRIEVAL={}
log=ROOT/'data/metadata/retrieval_log_2026-12-12.json'
if log.exists():
 for x in json.loads(log.read_text()): RETRIEVAL[x['dataset_id']]=x

def labelmap(dim):
 c=dim.get('category',{}); idx=c.get('index',{}); labs=c.get('label',{})
 if isinstance(idx,dict): return {int(v): (k,labs.get(k,k)) for k,v in idx.items()}
 return {i:(k,labs.get(k,k)) for i,k in enumerate(idx)}

def num(v):
 if v is None or str(v).strip() in ('',':'): return ''
 s=str(v).strip().replace('\u00a0','').replace(' ','')
 if ',' in s and '.' not in s: s=s.replace(',','.')
 try:
  n=float(s)
  return int(n) if n.is_integer() else n
 except ValueError:return v

def parse_year_period(s):
 m=re.search(r'(19|20)\d{2}',str(s))
 if not m:return '',str(s),''
 year=int(m.group(0));p=str(s)
 q=re.search(r'Q([1-4])|([1-4])Q',p,re.I);mo=re.search(r'M(0?[1-9]|1[0-2])',p,re.I)
 if q:return year,p,'Q'
 if mo:return year,p,'M'
 return year,p,'A'

def write_record(writers,row):
 writers['master'].writerow([row.get(c,'') for c in COLS])
 RUN_COUNTS['master']+=1
 cat=row.get('indicator_category','')
 if cat in writers:
  writers[cat].writerow([row.get(c,'') for c in CATEGORY_COLS[cat]])
  RUN_COUNTS[cat]+=1

def base_row(**kw):
 r={c:'' for c in COLS};r.update(kw);return r

def eurostat_rows(path):
 doc=json.loads(path.read_text(encoding='utf-8'));ids=doc['id'];sizes=doc['size'];dims=doc['dimension'];maps={k:labelmap(dims[k]) for k in ids}
 ds=path.stem;code,name,cat,default_unit=META[ds]; vals=doc.get('value',{})
 if isinstance(vals,list): items=((i,v) for i,v in enumerate(vals) if v is not None)
 else: items=((int(i),v) for i,v in vals.items() if v is not None)
 statuses=doc.get('status',{})
 for offset,val in items:
  n=offset;coords=[0]*len(sizes)
  for i in range(len(sizes)-1,-1,-1):coords[i]=n%sizes[i];n//=sizes[i]
  dims_code={ids[i]:maps[ids[i]].get(coords[i],('', ''))[0] for i in range(len(ids))}
  dims_label={ids[i]:maps[ids[i]].get(coords[i],('', ''))[1] for i in range(len(ids))}
  per=dims_code.get('time',dims_code.get('TIME_PERIOD',''))
  year,period,freq=parse_year_period(per)
  if not year or year<2015 or year>2025: continue
  unitcode=dims_code.get('unit','');unitlabel=dims_label.get('unit','')
  code_i,name_i=code,name
  if ds=='lfsi_emp_a':
   ind=dims_code.get('indic_em','');unitcode=dims_code.get('unit','')
   if ind=='ACT' and unitcode=='PC_POP':code_i='labour_force_participation_rate';name_i='Labour-force participation rate ages 20–64'
   elif ind=='ACT':code_i='labour_force';name_i='Persons in the labour force ages 20–64'
   elif ind=='EMP_LFS' and unitcode=='PC_POP':code_i='employment_rate';name_i='Employment rate ages 20–64'
   elif ind=='EMP_LFS':code_i='employment';name_i='Employment (resident population concept, LFS), ages 20–64'
  if ds=='jvs_a_rate_r2':
   # Eurostat's 'unit' dimension distinguishes annual vs three-year averaging; the rate's physical unit is percent.
   unitlabel='percent (job vacancy rate)'
  if ds=='nama_10_gdp': unitlabel=dims_label.get('unit',unitcode)
  st=''
  if isinstance(statuses,dict):st=statuses.get(str(offset),'')
  elif isinstance(statuses,list) and offset<len(statuses):st=statuses[offset] or ''
  typ='Estimate' if str(st).lower()=='e' else 'Historical observation'
  occ_sector=dims_code.get('nace_r2','')
  cls='NACE Rev. 2' if occ_sector else ('ISCED 2011' if 'isced11' in dims_code else '')
  notes={'source_dimensions':{k:{'code':dims_code[k],'label':dims_label[k]} for k in dims_code if k not in ['geo','time','freq','sex','age','nace_r2']},'source_flag':st}
  url=RETRIEVAL.get(ds,{}).get('url',f'https://ec.europa.eu/eurostat/databrowser/view/{ds}/default/table')
  row=base_row(country_code=dims_code.get('geo',''),country_name=COUNTRY.get(dims_code.get('geo',''),dims_label.get('geo','')),year=year,period=period,indicator_code=code_i,indicator_name=name_i,indicator_category=cat,value=num(val),unit=unitlabel or default_unit,frequency=dims_code.get('freq',freq),age_group=dims_code.get('age',''),sex=dims_code.get('sex',''),economic_sector=occ_sector,region_code='',classification_system=cls,observation_type=typ,source_provider='Eurostat',source_dataset_id=ds,source_url=url,retrieval_date='2026-12-12',observation_status=st or 'observed',methodology_notes=json.dumps(notes,ensure_ascii=False,separators=(',',':')))
  yield row

def derived_working_age_growth(writers):
 p=ROOT/'data/raw/eurostat/demo_pjanbroad.json'
 doc=json.loads(p.read_text(encoding='utf-8'));ids=doc['id'];sizes=doc['size'];dims=doc['dimension'];maps={k:labelmap(dims[k]) for k in ids}
 pos={k:ids.index(k) for k in ids};values={}
 raw=doc.get('value',{})
 items=((int(k),v) for k,v in raw.items()) if isinstance(raw,dict) else enumerate(raw)
 for off,val in items:
  if val is None:continue
  n=off;coords=[0]*len(sizes)
  for i in range(len(sizes)-1,-1,-1):coords[i]=n%sizes[i];n//=sizes[i]
  codes={ids[i]:maps[ids[i]].get(coords[i],('', ''))[0] for i in range(len(ids))}
  if codes.get('age')!='Y15-64' or codes.get('sex')!='T':continue
  year,period,_=parse_year_period(codes.get('time',''))
  if year:values.setdefault(codes.get('geo',''),{})[year]=num(val)
 url=RETRIEVAL.get('demo_pjanbroad',{}).get('url','https://ec.europa.eu/eurostat/databrowser/view/demo_pjanbroad/default/table')
 for geo,series in values.items():
  for year in sorted(series):
   prev=series.get(year-1);cur=series[year]
   if prev in ('',None,0) or cur in ('',None) or year<2016:continue
   growth=(float(cur)/float(prev)-1)*100
   row=base_row(country_code=geo,country_name=COUNTRY.get(geo,geo),year=year,period=str(year),indicator_code='working_age_population_growth_yoy',indicator_name='Year-on-year working-age population growth (ages 15–64)',indicator_category='demographics',value=round(growth,8),unit='percent year-on-year',frequency='A',age_group='Y15-64',sex='T',observation_type='Estimate',source_provider='Eurostat',source_dataset_id='demo_pjanbroad',source_url=url,retrieval_date='2026-12-12',observation_status='derived',methodology_notes='Derived as (current-year population / previous-year population - 1) * 100 using adjacent historical Eurostat Y15-64 observations; no interpolation.')
   write_record(writers,row)

def stats_population(writers):
 p=ROOT/'data/raw/network_pilot/OGD_bevstandjbab2002_BevStand_2025.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f,delimiter=';'):
   r=base_row(country_code='AT',country_name='Austria',year=2025,period='2025',indicator_code='population_single_year_age',indicator_name='Population at beginning of year by sex, municipality and single-year age',indicator_category='demographics',value=num(x.get('F-ISIS-1')),unit='persons',frequency='A',age_group=x.get('C-GALTEJ112-0',''),sex=x.get('C-C11-0',''),region_code=x.get('C-GRGEMAKT-0',''),classification_system='Statistics Austria single-year-age and municipality codes',observation_type='Historical observation',source_provider='Statistik Austria',source_dataset_id='OGD_bevstandjbab2002_BevStand_2025',source_url='https://data.statistik.gv.at/data/OGD_bevstandjbab2002_BevStand_2025.csv',retrieval_date='2026-12-12',observation_status='observed',methodology_notes='Raw source category codes retained. Dataset title states population at beginning of year 2025; not a projection.')
   write_record(writers,r)

def stats_rates(writers,ds,measures,cat):
 p=ROOT/'data/raw/network_pilot'/f'{ds}.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f,delimiter=';'):
   time=x.get('C-AKEQUOT_ZEIT-0','');year,period,freq=parse_year_period(time)
   if not year or year<2015 or year>2025:continue
   classcol=next((k for k in x if k.startswith('C-') and k!='C-AKEQUOT_ZEIT-0'),'')
   for valuecol,code,name,unit in measures:
    v=num(x.get(valuecol,''))
    if v=='':continue
    r=base_row(country_code='AT',country_name='Austria',year=year,period=period,indicator_code=code,indicator_name=name,indicator_category=cat,value=v,unit=unit,frequency=freq,age_group='',sex='',classification_system='Statistics Austria AKE quota classification codes',observation_type='Historical observation',source_provider='Statistik Austria',source_dataset_id=ds,source_url=f'https://data.statistik.gv.at/data/{ds}.csv',retrieval_date='2026-12-12',observation_status='observed',methodology_notes=json.dumps({'time_code':time,'source_classification_code':x.get(classcol,'')},ensure_ascii=False))
    write_record(writers,r)

def ams_rows(writers,filename,source_id,indicator_prefix,source_url,name,unit,year_min=2015,year_max=2025):
 p=ROOT/filename; n=0; skipped_year=0
 opener=gzip.open if str(p).endswith('.gz') else open
 with opener(p,'rt',encoding='latin-1',newline='') as f:
  rd=csv.DictReader(f,delimiter=';')
  for x in rd:
   per=x.get('Datum','');year,period,_=parse_year_period(per)
   if not year or year<year_min or year>year_max:skipped_year+=1;continue
   value=num(x.get('BESTAND',x.get('Bestand','')))
   if value=='':continue
   measure='registered_vacancies_stock' if indicator_prefix=='vacancy' else 'registered_unemployed_stock'
   notes=({'nationality':x.get('Nationalitaet','')} if x.get('Nationalitaet') else {})
   r=base_row(country_code='AT',country_name='Austria',year=year,period=period,indicator_code=measure,indicator_name=name,indicator_category='occupational_shortages',value=value,unit=unit,frequency='M',sex=x.get('Geschlecht',''),economic_sector=x.get('Berufssektor',''),occupation_code=x.get('Berufs4Steller',''),occupation_name=x.get('Berufs4StellerBez',''),region_code=x.get('RGSCode',''),region_name=x.get('RGSName',''),classification_system='AMS Berufssystematik (4-digit)',observation_type='Historical observation',source_provider='AMS Austria',source_dataset_id=source_id,source_url=source_url,retrieval_date='2026-12-12',observation_status='observed',methodology_notes=json.dumps(notes,ensure_ascii=False,separators=(',',':')))
   write_record(writers,r);n+=1
 print(f'AMS {indicator_prefix}: processed {n} stock observations; rows outside 2015–2025 or invalid dates {skipped_year}')

def oecd_rows(writers):
 p=ROOT/'data/raw/network_pilot/oecd_lfs_participation_2015q1_2025q4.csv'
 country_codes={'AUT':'AT','DEU':'DE','CHE':'CH'}
 url='https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_LF_WAP_Q,1.0/all?startPeriod=2015-Q1&endPeriod=2025-Q4&dimensionAtObservation=AllDimensions&format=csvfilewithlabels'
 with p.open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f):
   code=country_codes.get(x.get('REF_AREA',''))
   if not code:continue
   period=x.get('TIME_PERIOD','')
   if re.fullmatch(r'(19|20)\d{2}',period):year=int(period);freq='A'
   elif re.fullmatch(r'(19|20)\d{2}-Q[1-4]',period):year=int(period[:4]);freq='Q'
   else:continue
   # Keep all official breakdowns but only requested comparison geographies.
   notes={k:v for k,v in x.items() if k not in ['REF_AREA','Reference area','TIME_PERIOD','Time period','OBS_VALUE','Observation value','OBS_STATUS','Observation status'] and v}
   r=base_row(country_code=code,country_name=COUNTRY.get(code,x.get('Reference area','')),year=year,period=period,indicator_code='labour_force_participation_rate',indicator_name=x.get('Measure','Labour force participation rate'),indicator_category='labour_market',value=num(x.get('OBS_VALUE','')),unit=x.get('Unit of measure','source-defined'),frequency=x.get('FREQ',freq),age_group=x.get('AGE',''),sex=x.get('SEX',''),classification_system='',observation_type='Historical observation',source_provider='OECD',source_dataset_id='DSD_LFS@DF_IALFS_LF_WAP_Q',source_url=url,retrieval_date='2026-12-12',observation_status=x.get('OBS_STATUS','observed') or 'observed',methodology_notes=json.dumps(notes,ensure_ascii=False,separators=(',',':')))
   write_record(writers,r)

def main():
 final=ROOT/'data/final';final.mkdir(parents=True,exist_ok=True)
 master=final/'austria_labour_market_master.csv';tmp=final/'austria_labour_market_master.csv.tmp'
 if master.exists() and not (final/'austria_labour_market_master_header_only_previous.csv').exists():
  shutil.copy2(master,final/'austria_labour_market_master_header_only_previous.csv')
 paths={'master':tmp}
 for cat,fn in CATEGORY_FILES.items():paths[cat]=final/fn
 fps={k:p.open('w',encoding='utf-8',newline='') for k,p in paths.items()}
 writers={k:csv.writer(f) for k,f in fps.items()}
 writers['master'].writerow(COLS)
 for cat in CATEGORY_FILES:writers[cat].writerow(CATEGORY_COLS[cat])
 counts=RUN_COUNTS
 try:
  for p in sorted((ROOT/'data/raw/eurostat').glob('*.json')):
   ds=p.stem
   if ds not in META:continue
   for row in eurostat_rows(p):write_record(writers,row)
  derived_working_age_growth(writers)
  stats_population(writers)
  stats_rates(writers,'OGD_ake101_hvd_ogdonly_HVD_ETQUOTE_1',[
   ('F-AKEQUOT_ET','employment_rate_20_64','Employment rate ages 20–64','percent'),
   ('F-AKEQUOT_TZ','part_time_rate_20_64','Part-time employment rate ages 20–64','percent')],'labour_market')
  stats_rates(writers,'OGD_ake100_hvd_ogdonly_HVD_ALQUO_1',[
   ('F-AKEQUOT_AL','unemployment_rate_15_74','Unemployment rate ages 15–74','percent'),
   ('F-AKEQUOT_LAL','long_term_unemployment_rate_15_74','Long-term unemployment rate ages 15–74','percent')],'labour_market')
  ams_rows(writers,'data/raw/network_pilot/ams_occupational_vacancies_1.csv.gz','cfe25c2336d833e7e053c630070a709e','vacancy','https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv','Registered vacancies, stock','vacancies')
  ams_rows(writers,'data/raw/ams/AL_Berufe_Nationalitaet_RGS.csv.gz','cfe2ff7e9ad53c1ee053c630070ab129','unemployment','https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv','Registered unemployed, stock','persons',year_min=2025,year_max=2025)
  oecd_rows(writers)
 finally:
  for f in fps.values():f.close()
 tmp.replace(master)
 (ROOT/'data/metadata/integration_row_counts_2026-12-12.json').write_text(json.dumps(counts,indent=2),encoding='utf-8')
 print(json.dumps(counts,indent=2))
if __name__=='__main__':main()
