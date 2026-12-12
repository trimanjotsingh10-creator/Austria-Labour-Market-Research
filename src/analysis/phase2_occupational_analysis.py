#!/usr/bin/env python3
"""Rebuild Phase 2 occupational analysis outputs from the read-only DuckDB view.
Run from the repository root with DuckDB and Matplotlib available on PYTHONPATH.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / 'database/austria_research.duckdb'
SQL = ROOT / 'sql/phase2_occupational_analysis.sql'
TABLES = ROOT / 'outputs/tables'; FIGURES = ROOT / 'outputs/figures'
REPORT = ROOT / 'reports/phase2_occupational_analysis.md'
for path in (TABLES, FIGURES, REPORT.parent): path.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)
con.execute(SQL.read_text())  # only temporary views in this read-only connection
initial_count = con.execute('SELECT count(*) FROM complete_labour_market_data').fetchone()[0]

# Annual mean of monthly observed AMS stocks, national across observed AMS4 offices.
occ = con.execute("""SELECT coalesce(v.year,u.year) AS observation_year,
 coalesce(v.occupation_code_norm,u.occupation_code_norm) occupation_code,
 coalesce(v.occupation_name,u.occupation_name) occupation_name,
 v.annual_mean_monthly_registered_vacancies,
 v.months_observed vacancy_months_observed,v.mean_offices_observed vacancy_mean_offices_observed,
 u.annual_mean_monthly_registered_unemployed,
 u.months_observed unemployed_months_observed,u.mean_offices_observed unemployed_mean_offices_observed,
 coalesce(v.source_rows,0) vacancy_source_rows,coalesce(u.source_rows,0) unemployed_source_rows
 FROM p2_vacancy_occupation_year v FULL OUTER JOIN p2_unemployed_occupation_year u
 ON v.year=u.year AND v.occupation_code_norm=u.occupation_code_norm
 AND lower(trim(v.occupation_name))=lower(trim(u.occupation_name))
 ORDER BY 2,1""").fetchall()
ocols=['observation_year','occupation_code','occupation_name','vacancies_mean_monthly_observed','vacancy_months_observed','vacancy_mean_offices_observed','registered_unemployed_mean_monthly_observed','unemployed_months_observed','unemployed_mean_offices_observed','vacancy_source_rows','unemployed_source_rows']
occ_rows=[dict(zip(ocols,r)) for r in occ]
for r in occ_rows: r['year']=r.pop('observation_year')
by_occ=defaultdict(list)
for r in occ_rows: by_occ[r['occupation_code']].append(r)
for code, rows in by_occ.items():
 rows.sort(key=lambda x:x['year'])
 prev=None; prev_year=None
 for r in rows:
  val=r['vacancies_mean_monthly_observed']
  r['vacancy_growth_yoy_pct']=(100*(val/prev-1)) if val is not None and prev not in (None,0) and prev_year==r['year']-1 else None
  prev=val; prev_year=r['year']
  # set unemployment growth separately by matching previous year, avoiding missing values as zeros
  r['registered_unemployed_growth_yoy_pct']=None
  r['registered_unemployed_to_vacancy_ratio']=None
  r['ratio_months']=None
  r['ratio_matched_office_occupation_month_cells']=None

# Pairwise pressure measure requires same month, same AMS office, same occupation, exact normalized name,
# and all four sex × nationality combinations observed in the registered-unemployed stock.
pressure=con.execute("""SELECT year,occupation_code_norm,occupation_name,
 matched_mean_monthly_registered_vacancies,matched_mean_monthly_registered_unemployed,
 matched_unemployed_to_vacancy_ratio,matched_months,matched_office_occupation_month_cells
 FROM p2_pressure_occupation_year ORDER BY occupation_code_norm,year""").fetchall()
pcols=['year','occupation_code','occupation_name','matched_mean_monthly_registered_vacancies','matched_mean_monthly_registered_unemployed','matched_unemployed_to_vacancy_ratio','matched_months','matched_office_occupation_month_cells']
prows=[dict(zip(pcols,r)) for r in pressure]
for r in prows:
 r['ratio_basis']='AMS4 occupation × office × month matched cells; M/W × Inländer_innen/Ausländer_innen all present'
 r['classification_system']='AMS4'
 r['source_provider']='AMS'
 r['source_dataset_id']='cfe25c2336d833e7e053c630070a709e; cfe2ff7e9ad53c1ee053c630070ab129'
 r['source_url']='https://www.ams.at/arbeitsmarktdaten-und-medien/arbeitsmarkt-daten-und-arbeitsmarkt-forschung/arbeitsmarktdaten'
 r['comparability_status']='Source-specific AMS; Austria only'

# Attach matched ratios to annual occupational trends without filling unmatched periods.
pressure_idx={(r['occupation_code'],r['year']):r for r in prows}
for r in occ_rows:
 p=pressure_idx.get((r['occupation_code'],r['year']))
 if p:
  r['registered_unemployed_to_vacancy_ratio']=p['matched_unemployed_to_vacancy_ratio']
  r['ratio_months']=p['matched_months']
  r['ratio_matched_office_occupation_month_cells']=p['matched_office_occupation_month_cells']
for code, rows in by_occ.items():
 rows.sort(key=lambda x:x['year']); prev=None; prev_year=None
 for r in rows:
  val=r['registered_unemployed_mean_monthly_observed']
  r['registered_unemployed_growth_yoy_pct']=(100*(val/prev-1)) if val is not None and prev not in (None,0) and prev_year==r['year']-1 else None
  prev=val; prev_year=r['year']

# Cross-country NACE sector data: annual survey vacancy rate (AVG_A) matched only by exact NACE sector,
# country, year, plus employment under the Eurostat domestic concept; no sector totals are summed.
sector=con.execute("""SELECT coalesce(v.country_code,e.country_code) country_code,
 coalesce(v.country_name,e.country_name) country_name,coalesce(v.year,e.year) AS observation_year,
 coalesce(v.economic_sector,e.economic_sector) economic_sector,
 v.job_vacancy_rate_pct,e.sector_employment_thousand_persons,
 v.classification_system vacancy_classification,e.classification_system employment_classification,
 v.comparability_status vacancy_comparability,e.comparability_status employment_comparability,
 v.source_provider vacancy_source_provider,e.source_provider employment_source_provider,
 v.source_dataset_id vacancy_source_dataset_id,e.source_dataset_id employment_source_dataset_id,
 v.source_url vacancy_source_url,e.source_url employment_source_url,
 v.methodology_notes vacancy_methodology_notes,e.methodology_notes employment_methodology_notes
 FROM p2_sector_vacancy_rate v FULL OUTER JOIN p2_sector_employment e
 ON v.country_code=e.country_code AND v.year=e.year AND v.economic_sector=e.economic_sector
 ORDER BY 1,4,3""").fetchall()
scols=['country_code','country_name','observation_year','economic_sector','job_vacancy_rate_pct','sector_employment_thousand_persons','vacancy_classification','employment_classification','vacancy_comparability','employment_comparability','vacancy_source_provider','employment_source_provider','vacancy_source_dataset_id','employment_source_dataset_id','vacancy_source_url','employment_source_url','vacancy_methodology_notes','employment_methodology_notes']
sector_rows=[dict(zip(scols,r)) for r in sector]
for r in sector_rows: r['year']=r.pop('observation_year')

# Federal state comparison uses AMS regional-office codes: first digit groups offices into the state.
# Means use observed monthly office stocks; ratios use the exact matched occupation-office-month cells.
state_names={'1':'Burgenland','2':'Carinthia','3':'Lower Austria','4':'Upper Austria','5':'Salzburg','6':'Styria','7':'Tyrol','8':'Vorarlberg','9':'Vienna'}
rm=con.execute("""SELECT year,period,left(region_code,1) state_digit,
 sum(observed_registered_vacancies) AS vacancies_observed,
 sum(observed_registered_unemployed) AS unemployed_observed,
 count(*) FILTER(WHERE observed_registered_vacancies IS NOT NULL) vacancy_offices,
 count(*) FILTER(WHERE observed_registered_unemployed IS NOT NULL) unemployed_offices,
 sum(observed_registered_vacancies) FILTER(WHERE both_sources_observed) matched_vacancies,
 sum(observed_registered_unemployed) FILTER(WHERE both_sources_observed) matched_unemployed,
 count(*) FILTER(WHERE both_sources_observed) matched_offices
 FROM p2_region_month WHERE regexp_matches(region_code,'^[1-9][0-9]{2}$')
 GROUP BY year,period,state_digit ORDER BY year,period,state_digit""").fetchall()
rmd=defaultdict(list)
for row in rm:
 year,period,digit,v,u,nv,nu,mv,mu,nm=row
 rmd[(digit,year)].append({'period':period,'v':v,'u':u,'nv':nv,'nu':nu,'mv':mv,'mu':mu,'nm':nm})
matched_region_rows=con.execute("""SELECT year,period,left(region_code,1) state_digit,
 sum(matched_registered_vacancies),sum(matched_registered_unemployed),count(DISTINCT region_code) matched_offices
 FROM p2_matched_region_month WHERE regexp_matches(region_code,'^[1-9][0-9]{2}$')
 GROUP BY year,period,state_digit ORDER BY year,period,state_digit""").fetchall()
matched_rmd=defaultdict(list)
for year,period,digit,mv,mu,noffices in matched_region_rows:
 matched_rmd[(digit,year)].append({'mv':mv,'mu':mu,'noffices':noffices})
regional=[]
for (digit,year), months in sorted(rmd.items()):
 def mean(vals):
  vals=[x for x in vals if x is not None]
  return sum(vals)/len(vals) if vals else None
 regional.append({'country_code':'AT','country_name':'Austria','year':year,'region_code_prefix':digit,
  'region_name':state_names[digit],'region_level':'Bundesland (derived from AMS regional-office code prefix)',
  'mean_monthly_registered_vacancies_observed':mean([x['v'] for x in months]),
  'mean_monthly_registered_unemployed_observed':mean([x['u'] for x in months]),
  'mean_vacancy_offices_observed':mean([x['nv'] for x in months]),
  'mean_unemployed_offices_observed':mean([x['nu'] for x in months]),
  'matched_region_months':sum(x['noffices'] for x in matched_rmd.get((digit,year),[])),
  'matched_unemployed_to_vacancy_ratio':(sum(x['mu'] for x in matched_rmd.get((digit,year),[]))/sum(x['mv'] for x in matched_rmd.get((digit,year),[]))) if sum(x['mv'] for x in matched_rmd.get((digit,year),[]))>0 else None,
  'months_with_vacancy_observations':sum(x['v'] is not None for x in months),
  'months_with_unemployed_observations':sum(x['u'] is not None for x in months),
  'source_provider':'AMS','source_dataset_id':'cfe25c2336d833e7e053c630070a709e; cfe2ff7e9ad53c1ee053c630070ab129',
  'source_url':ams_url if 'ams_url' in globals() else 'https://www.ams.at/arbeitsmarktdaten-und-medien/arbeitsmarkt-daten-und-arbeitsmarkt-forschung/arbeitsmarktdaten',
  'methodology_notes':'Mean of observed monthly AMS office stock records; first digit of three-digit AMS region code groups office regions into federal states; missing rows not zero-filled. Ratio uses exact matched occupation-office-month cells with all sex × nationality groups present.'})
for year in sorted({r['year'] for r in regional}):
 vals=[r['mean_monthly_registered_vacancies_observed'] for r in regional if r['year']==year and r['mean_monthly_registered_vacancies_observed'] is not None]
 denom=sum(vals) if vals else None
 for r in regional:
  if r['year']==year:
   v=r['mean_monthly_registered_vacancies_observed']
   r['share_of_observed_registered_vacancies_pct']=100*v/denom if v is not None and denom else None

# Add the strictly comparable Eurostat sector rows to the long annual trend table.
trend_header=['analysis_level','country_code','country_name','year','period','region_code','region_name','occupation_code','occupation_name','classification_system','economic_sector','registered_vacancies_mean_monthly_observed','registered_unemployed_mean_monthly_observed','vacancy_growth_yoy_pct','registered_unemployed_growth_yoy_pct','registered_unemployed_to_vacancy_ratio','ratio_months','ratio_matched_office_occupation_month_cells','job_vacancy_rate_pct','sector_employment_thousand_persons','vacancy_months_observed','unemployed_months_observed','vacancy_mean_offices_observed','unemployed_mean_offices_observed','source_provider','source_dataset_id','source_url','source_title','source_license','source_attribution','comparability_status','methodology_notes']
trend_rows=[]
ams_url='https://www.ams.at/arbeitsmarktdaten-und-medien/arbeitsmarkt-daten-und-arbeitsmarkt-forschung/arbeitsmarktdaten'
for r in occ_rows:
 trend_rows.append({'analysis_level':'AMS registered occupational stock, annual mean of monthly observed office records','country_code':'AT','country_name':'Austria','year':r['year'],'period':str(r['year']),'occupation_code':r['occupation_code'],'occupation_name':r['occupation_name'],'classification_system':'AMS4; vacancy B-prefix removed only after code/name cross-check','registered_vacancies_mean_monthly_observed':r['vacancies_mean_monthly_observed'],'registered_unemployed_mean_monthly_observed':r['registered_unemployed_mean_monthly_observed'],'vacancy_growth_yoy_pct':r['vacancy_growth_yoy_pct'],'registered_unemployed_growth_yoy_pct':r['registered_unemployed_growth_yoy_pct'],'registered_unemployed_to_vacancy_ratio':r['registered_unemployed_to_vacancy_ratio'],'ratio_months':r['ratio_months'],'ratio_matched_office_occupation_month_cells':r['ratio_matched_office_occupation_month_cells'],'vacancy_months_observed':r['vacancy_months_observed'],'unemployed_months_observed':r['unemployed_months_observed'],'vacancy_mean_offices_observed':r['vacancy_mean_offices_observed'],'unemployed_mean_offices_observed':r['unemployed_mean_offices_observed'],'source_provider':'AMS','source_dataset_id':'cfe25c2336d833e7e053c630070a709e; cfe2ff7e9ad53c1ee053c630070ab129','source_url':'https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv; https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv','source_title':'Offene Stellen nach Berufen - Bestand (OS_Berufs4Steller_RGS.csv); Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang (AL_Berufe_Nationalitaet_RGS.csv)','source_license':'CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.en)','source_attribution':'AMS Österreich; monthly registered occupation data aggregated to annual means and matched-cell ratios by project authors; CC BY 4.0.','comparability_status':'Source-specific AMS4; Austria only','methodology_notes':'Observed monthly registered stocks summed over available AMS offices and averaged over observed months; absent cells not replaced with zero. Ratio uses matched office-month-occupation observations with all four sex × nationality groups observed.'})
for r in sector_rows:
 trend_rows.append({'analysis_level':'Eurostat sector observation; annual survey rate and employment, joined on exact NACE code','country_code':r['country_code'],'country_name':r['country_name'],'year':r['year'],'period':str(r['year']),'classification_system':'NACE Rev. 2','economic_sector':r['economic_sector'],'job_vacancy_rate_pct':r['job_vacancy_rate_pct'],'sector_employment_thousand_persons':r['sector_employment_thousand_persons'],'source_provider':'Eurostat','source_dataset_id':f"{r['vacancy_source_dataset_id'] or ''}; {r['employment_source_dataset_id'] or ''}".strip('; '),'source_url':f"{r['vacancy_source_url'] or ''}; {r['employment_source_url'] or ''}".strip('; '),'comparability_status':f"vacancy: {r['vacancy_comparability'] or 'unavailable'}; employment: {r['employment_comparability'] or 'unavailable'}",'methodology_notes':'Job-vacancy rate is Eurostat annual-average survey measure (AVG_A; TOTAL size class); sector employment is thousand persons, domestic concept. Preserve distinct measures; no inference that registered AMS vacancies equal total vacancies.'})

def write_csv(path, header, rows):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=header,extrasaction='ignore');w.writeheader();w.writerows(rows)
write_csv(TABLES/'phase2_occupational_trends.csv',trend_header,trend_rows)
reg_header=['country_code','country_name','year','region_code_prefix','region_name','region_level','mean_monthly_registered_vacancies_observed','mean_monthly_registered_unemployed_observed','mean_vacancy_offices_observed','mean_unemployed_offices_observed','share_of_observed_registered_vacancies_pct','matched_region_months','matched_unemployed_to_vacancy_ratio','months_with_vacancy_observations','months_with_unemployed_observations','source_provider','source_dataset_id','source_url','source_title','source_license','source_attribution','methodology_notes']
for row in regional:
 row.update(source_title='Offene Stellen nach Berufen - Bestand (OS_Berufs4Steller_RGS.csv); Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang (AL_Berufe_Nationalitaet_RGS.csv)',source_license='CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.en)',source_attribution='AMS Österreich; regional monthly registered stocks aggregated by project authors from the cited distributions; CC BY 4.0.',source_url='https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv; https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv')
write_csv(TABLES/'phase2_regional_comparison.csv',reg_header,regional)
press_header=['year','occupation_code','occupation_name','matched_mean_monthly_registered_vacancies','matched_mean_monthly_registered_unemployed','matched_unemployed_to_vacancy_ratio','matched_months','matched_office_occupation_month_cells','ratio_basis','classification_system','source_provider','source_dataset_id','source_url','source_title','source_license','source_attribution','comparability_status']
for row in prows:
 row.update(source_title='Offene Stellen nach Berufen - Bestand (OS_Berufs4Steller_RGS.csv); Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang (AL_Berufe_Nationalitaet_RGS.csv)',source_license='CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.en)',source_attribution='AMS Österreich; registered monthly occupation stocks aggregated into matched-cell ratios by project authors; CC BY 4.0.',source_url='https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv; https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv')
write_csv(TABLES/'phase2_occupation_pressure.csv',press_header,prows)

# Figures. Occupation plot is limited to top 8 by 2023-25 mean registered vacancy stock, not shortage rank.
recent=defaultdict(list)
for r in occ_rows:
 if 2023 <= r['year'] <= 2025 and r['vacancies_mean_monthly_observed'] is not None:
  recent[r['occupation_code']].append((r['occupation_name'],r['vacancies_mean_monthly_observed']))
rank=sorted(((sum(v for _,v in xs)/len(xs),code,xs[0][0]) for code,xs in recent.items() if len(xs)==3),reverse=True)[:8]
fig,ax=plt.subplots(figsize=(11,6),constrained_layout=True)
for _,code,name in rank:
 points=sorted((r['year'],r['vacancies_mean_monthly_observed']) for r in occ_rows if r['occupation_code']==code and r['vacancies_mean_monthly_observed'] is not None)
 short_names={'4018':'Retail sales workers','5121':'Waiters','2421':'Electricians','3901':'Goods sorters and packers','4007':'Food retailers','5201':'Cooks','8081':'Nursing auxiliaries','5436':'Cleaners'}
 ax.plot([p[0] for p in points],[p[1] for p in points],marker='o',lw=2,label=f'{code} {short_names.get(code, name[:24])}')
ax.set_title('Largest observed AMS registered-vacancy stocks by occupation\n(Top 8 based on 2023–2025 annual means)')
ax.set_xlabel('Year');ax.set_ylabel('Mean monthly registered vacancies, observed office records');ax.set_xticks(range(2019,2026));ax.grid(alpha=.25);ax.legend(fontsize=8,frameon=False)
fig.text(0.01,0.005,'AMS Österreich — Offene Stellen nach Berufen - Bestand | OS_Berufs4Steller_RGS.csv (cfe25c2336d833e7e053c630070a709e): https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv\nArbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang | AL_Berufe_Nationalitaet_RGS.csv (cfe2ff7e9ad53c1ee053c630070ab129): https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv | CC BY 4.0: https://creativecommons.org/licenses/by/4.0/deed.en | Monthly registered stocks aggregated by project authors.',fontsize=6.1,ha='left',va='bottom')
fig.savefig(FIGURES/'phase2_occupational_trends.png',dpi=180,bbox_inches='tight',pad_inches=0.1);plt.close(fig)
# Regional figure: state-level observed counts and matched-cell unemployment/vacancy ratio, both kept distinct.
y2025=[r for r in regional if r['year']==2025]
y2025.sort(key=lambda r:r['mean_monthly_registered_vacancies_observed'] or 0,reverse=True)
fig,axs=plt.subplots(1,2,figsize=(13,5.5),constrained_layout=True)
axs[0].barh([r['region_name'] for r in reversed(y2025)],[r['mean_monthly_registered_vacancies_observed'] for r in reversed(y2025)],color='#b44745')
axs[0].set_title('Observed registered vacancies by state, 2025');axs[0].set_xlabel('Mean monthly stock; observed AMS-office records');axs[0].grid(axis='x',alpha=.25)
rat=[r for r in y2025 if r['matched_unemployed_to_vacancy_ratio'] is not None]
rat.sort(key=lambda r:r['matched_unemployed_to_vacancy_ratio'])
axs[1].barh([r['region_name'] for r in rat],[r['matched_unemployed_to_vacancy_ratio'] for r in rat],color='#4e79a7')
axs[1].set_title('Registered unemployed per registered vacancy\n(matched occupation-office-month cells)');axs[1].set_xlabel('Ratio');axs[1].grid(axis='x',alpha=.25)
fig.suptitle('Regional patterns in Austria, 2025',fontsize=14,fontweight='bold')
fig.text(0.01,0.005,'AMS Österreich — Offene Stellen nach Berufen - Bestand | OS_Berufs4Steller_RGS.csv (cfe25c2336d833e7e053c630070a709e): https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv\nArbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang | AL_Berufe_Nationalitaet_RGS.csv (cfe2ff7e9ad53c1ee053c630070ab129): https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv | CC BY 4.0: https://creativecommons.org/licenses/by/4.0/deed.en | Monthly registered stocks aggregated by project authors.',fontsize=6.1,ha='left',va='bottom')
fig.savefig(FIGURES/'phase2_regional_comparison.png',dpi=180,bbox_inches='tight',pad_inches=0.1);plt.close(fig)

# Summary metrics and narrative findings.
source_counts=con.execute("""SELECT indicator_code,count(*) n,min(year) y0,max(year) y1,
 count(DISTINCT occupation_code) occupations,count(DISTINCT region_code) regions,
 string_agg(DISTINCT unit,'; '),string_agg(DISTINCT frequency,'; '),
 string_agg(DISTINCT classification_system,'; ')
 FROM complete_labour_market_data WHERE indicator_code IN
 ('registered_vacancies_stock','registered_unemployed_stock','job_vacancy_rate','sector_employment')
 GROUP BY indicator_code ORDER BY indicator_code""").fetchall()
sector_2025=[r for r in sector_rows if r['country_code']=='AT' and r['year']==2025 and r['job_vacancy_rate_pct'] is not None]
sector_top=sorted(sector_2025,key=lambda r:r['job_vacancy_rate_pct'],reverse=True)[:5]
pressure2025=[r for r in prows if r['year']==2025 and r['matched_unemployed_to_vacancy_ratio'] is not None and r['matched_mean_monthly_registered_vacancies'] is not None and r['matched_mean_monthly_registered_vacancies']>=10 and r['matched_months']>=10]
pressure_low=sorted(pressure2025,key=lambda r:r['matched_unemployed_to_vacancy_ratio'])[:8]
occ2025=[r for r in occ_rows if r['year']==2025 and r['vacancies_mean_monthly_observed'] is not None]
occ_top=sorted(occ2025,key=lambda r:r['vacancies_mean_monthly_observed'],reverse=True)[:10]
region_top=y2025[:3]; region_low=y2025[-3:]
# Annual observed system-level counts for trend.
annual_stock=con.execute("""SELECT year,avg(monthly_vacancies) FROM (SELECT year,period,sum(observed_registered_vacancies) monthly_vacancies FROM p2_vacancy_region_month GROUP BY year,period) GROUP BY year ORDER BY year""").fetchall()
# Exact occupation crosswalk diagnostics.
crosswalk=con.execute("""WITH v AS (SELECT DISTINCT occupation_code_norm,occupation_name_norm FROM p2_vacancy_source), u AS (SELECT DISTINCT occupation_code_norm,occupation_name_norm FROM p2_unemployed_source) SELECT count(DISTINCT v.occupation_code_norm),count(DISTINCT v.occupation_code_norm) FILTER(WHERE lower(trim(v.occupation_name_norm))=lower(trim(u.occupation_name_norm))) FROM v JOIN u USING(occupation_code_norm)""").fetchone()
matched_cells=con.execute('SELECT sum(matched_office_occupation_cells),count(*) FROM p2_matched_occ_month').fetchone()
months_by_stock=con.execute("""SELECT indicator_code,count(DISTINCT period),min(period),max(period) FROM complete_labour_market_data WHERE indicator_code IN ('registered_vacancies_stock','registered_unemployed_stock') AND year BETWEEN 2019 AND 2025 GROUP BY indicator_code""").fetchall()
final_count=con.execute('SELECT count(*) FROM complete_labour_market_data').fetchone()[0]
con.close()
assert initial_count==final_count, 'source view count changed unexpectedly'

lines=[]
for r in occ_top:
 lines.append(f"- **{r['occupation_code']} — {r['occupation_name']}:** {r['vacancies_mean_monthly_observed']:,.1f} mean monthly registered vacancies in 2025; "+(f"{r['vacancy_growth_yoy_pct']:+.1f}% annual change from 2024." if r['vacancy_growth_yoy_pct'] is not None else 'no prior-year growth calculation.'))
ratio_lines=[]
for r in pressure_low:
 ratio_lines.append(f"- **{r['occupation_code']} — {r['occupation_name']}:** {r['matched_unemployed_to_vacancy_ratio']:.2f} registered unemployed per registered vacancy on matched cells; matched in {r['matched_months']} months, with matched mean monthly vacancies {r['matched_mean_monthly_registered_vacancies']:.1f}.")
state_lines=[]
for r in region_top:
 state_lines.append(f"- **{r['region_name']}:** mean observed monthly registered-vacancy stock {r['mean_monthly_registered_vacancies_observed']:,.0f}; registered unemployment {r['mean_monthly_registered_unemployed_observed']:,.0f}; matched-cell unemployed/vacancy ratio {r['matched_unemployed_to_vacancy_ratio']:.2f}.")
sector_lines=[f"- **NACE {r['economic_sector']}:** annual-average job-vacancy rate {r['job_vacancy_rate_pct']:.1f}%"+(f"; employment {r['sector_employment_thousand_persons']:,.1f} thousand." if r['sector_employment_thousand_persons'] is not None else '.') for r in sector_top]
annual_text='; '.join(f'{y}: {v:,.0f}' for y,v in annual_stock)
report=f'''# Phase 2: Occupational shortages and labour demand\n\n## Questions and scope\n\nThis phase describes registered vacancy and registered unemployment stocks by AMS occupation and regional office in Austria from 2019–2025; it also examines comparable NACE sector measures. It asks where AMS-registered vacancy stocks are concentrated, how those observations changed over time, how they differ by Austrian federal state, and whether matched vacancy/unemployment observations show relative pressure. Germany, Switzerland, and EU-27 are compared only using Eurostat sector vacancy rates and sector employment where their NACE Rev. 2 definitions match. The international dataset has no comparable AMS4 occupational stock series.\n\n## Indicator audit and definitions\n\nThe actual view indicators are:\n\n- `registered_vacancies_stock`: AMS registered vacancy stock, monthly, unit `vacancies`, classification `AMS4`, Austria only. It is an administrative count of vacancies registered with AMS, not all open positions in the economy. Available through 2026 in the master, restricted here to 2019–2025.\n- `registered_unemployed_stock`: AMS registered unemployed stock, monthly, unit `persons`, classification `AMS4`, Austria only. It is administrative registered unemployment, not total unemployment under the Labour Force Survey definition. The data have sex categories `M`/`W` and nationality categories `Inländer_innen`/`Ausländer_innen`; observed categories are retained and summed only for descriptive totals.\n- `job_vacancy_rate`: Eurostat NACE Rev. 2 survey measure, annual, unit `percent (job vacancy rate)`. The source has both annual-average (`AVG_A`) and three-year-average (`AVG_3Y`) rows; only `AVG_A` with total size class is selected. It measures a broader survey-based vacancy concept and is not interchangeable with registered AMS vacancies.\n- `sector_employment`: Eurostat employment by NACE Rev. 2, annual, unit `thousand persons`, domestic concept (`EMP_DC`). It is joined to the survey vacancy rate only on exact country, year, and NACE code.\n\nAMS occupation identifiers use the `AMS4` classification. The vacancy series stores codes in the form `B` plus four digits (e.g. `B1631`); registered unemployment stores the corresponding four digits (e.g. `1631`). The audit found {crosswalk[0]} common codes and {crosswalk[1]} exact post-prefix occupation-label matches. Only these exact code-and-label matches are used in the occupation pressure calculation. No ISCO crosswalk is present, so occupational comparison across Austria, Germany, Switzerland, and EU-27 is not supported.\n\nAMS regional codes are three-digit office identifiers. The first digit maps to the nine Austrian federal states, and the regional comparison aggregates observed employment-office counts by that prefix. AMS office boundaries/names change over time (for example, several office names are combined), so the derived state grouping reduces but does not eliminate possible coverage discontinuities. Regional counts are administrative office-level figures, not population-normalized rates.\n\n## Methodology\n\nThe persistent DuckDB file was opened read-only. The SQL used to create temporary extraction views is saved at `sql/phase2_occupational_analysis.sql`; the Python analysis and figure generation is saved at `src/analysis/phase2_occupational_analysis.py`. The temporary SQL views exist only for the read-only analysis session and do not modify the database.\n\nFor the AMS series, records were selected for 2019–2025, monthly frequency, correct unit, AMS4 classification, and Austria. Observed regional stocks are summed to annual monthly totals by occupation and averaged over months with observations. Annual growth compares consecutive annual means; no missing values are replaced with zero. Sex-specific registered-unemployment observations are summed only where present; for pressure ratios, all four sex × nationality category combinations must be present at each matched office × month × occupation.\n\nThe occupation-level registered unemployed-to-vacancy ratio is calculated from the sum of registered unemployed and vacancies across the same matched office-month-occupation cells. This inner-matched measure is a diagnostic ratio on observed cells, not a national official ratio. Regional ratios aggregate those same matched occupation-office-month cells to state level; they are not ratios of unmatched administrative totals. Counts and shares are described as observed-record sums.\n\nSector rows retain NACE codes and source measures separately: Eurostat annual-average survey job-vacancy rate and employment in thousands. Different NACE aggregate codes can overlap, so sector rows are not summed across aggregate and detailed levels.\n\n## Descriptive results\n\n### Registered occupation demand and change\n\nThe following occupations had the largest 2025 annual mean observed AMS registered-vacancy stocks among the selected codes:\n\n{chr(10).join(lines)}\n\nThe annual mean of observed AMS vacancy-stock sums per month (summing only rows recorded for each month) was: {annual_text}. The series peaked in 2022 in this extract and then declined through 2025. This is a change in registered vacancy stock observations; it does not by itself indicate the trajectory of all job openings or hiring.\n\n### Matched occupation pressure ratios\n\nAmong 2025 occupations with at least 10 matched mean monthly vacancies and at least 10 matched months, the lowest registered unemployed-to-vacancy ratios were:\n\n{chr(10).join(ratio_lines) if ratio_lines else '- No occupations met the stated stability screen in 2025.'}\n\nThe screen is used only to avoid highlighting tiny or short-series ratios. A lower ratio means fewer registered unemployed persons than registered vacancies in the matched observed cells; it does not establish an economy-wide shortage, since some unemployed people may not be available or suitable and many vacancies are not registered with AMS.\n\n### Regional differences\n\nStates with the largest observed 2025 monthly registered-vacancy stock sums were:\n\n{chr(10).join(state_lines)}\n\nThese are absolute observed counts. They reflect state size, office coverage, occupation-reporting coverage, and vacancies registered with AMS; they are not normalized for workforce size. The regional figure also reports the matched-cell unemployment/vacancy ratio separately.\n\n### Sectoral employment and survey vacancy rates\n\nThe highest 2025 Austrian sector rates among exact NACE Rev. 2 observations were:\n\n{chr(10).join(sector_lines)}\n\nThe sector vacancy rate is a survey-based total-vacancy measure. The sector employment count is the domestic-concept employment series. These support sector-level context but must not be interpreted as AMS-registered vacancy counts. Country-specific missing sectors remain blank.\n\n## Preliminary interpretation\n\nThe AMS data show substantial recurring registered demand in several occupations, but the observed registered vacancy stock peaked during 2022 and was lower by 2025. A small matched-cell unemployed-to-vacancy ratio can flag occupations and places where registered vacancies are numerous relative to registered unemployed persons in the same recorded cells. These patterns justify closer study of recruitment constraints and skills matching, but they do not identify the cause of pressure. The NACE survey measures add a broader sectoral view, not an occupational shortage classification.\n\n## Limitations and shortage conclusion\n\n- AMS registered vacancies exclude vacancies not registered with AMS; they are not total vacancy counts. Registered unemployment excludes unemployed people outside the AMS register and is not the LFS unemployment measure.\n- The AMS records are sparse across occupation × office × month cells. A missing row is left missing, not treated as zero. Annual observed sums may therefore vary with cell coverage. Ratio calculations are restricted to matched cells, but remain incomplete if either source omits records.\n- Vacancy and unemployment occupational codes have different stored formats. The analysis uses the verified exact four-digit code and exact occupation-label crosswalk; unmatched occupations are excluded from ratios and remain in their respective trend series.\n- AMS4 is Austria-specific in this data. No comparable occupational AMS4 observations or classification crosswalk to ISCO are available for DE, CH, or EU-27.\n- Federal-state totals are derived from AMS office code prefixes. Office mergers and coverage changes may affect trends. Counts are absolute, not per-capita or standardized.\n- Eurostat job-vacancy-rate rows contain both annual and three-year averages; only annual average is used. Vacancy rates refer to survey-defined total vacancies; they cannot be equated with registered AMS stocks. NACE groups and sections can overlap.\n- The available file extends into 2026, but this phase stops at 2025 to avoid incomplete latest-year coverage.\n- Neither vacancies alone nor the ratios computed here constitute a formal shortage measure. The database contains no formal shortage classification, duration-to-fill, wage-bid, unmet demand, or employer-reported hiring difficulty series for a persistent-shortage determination.\n\n**Conclusion:** Evidence supports identifying occupations and states with notable registered demand pressure in the observed AMS data. It does **not** establish persistent labour shortages. A formal claim would require broader vacancy coverage and corroborating evidence, which are not available in the selected data.\n\n## Deliverables and checks\n\n- `outputs/tables/phase2_occupational_trends.csv`: {len(trend_rows):,} rows, AMS occupation-year records plus separate Eurostat NACE sector observations.\n- `outputs/tables/phase2_regional_comparison.csv`: {len(regional):,} Austrian state-year rows.\n- `outputs/tables/phase2_occupation_pressure.csv`: {len(prows):,} matched occupation-year pressure rows.\n- Figures: `outputs/figures/phase2_occupational_trends.png` and `outputs/figures/phase2_regional_comparison.png`.\n- SQL and Python reproducer: `sql/phase2_occupational_analysis.sql`, `src/analysis/phase2_occupational_analysis.py`.\n- Source view row count before/after read-only analysis: {initial_count:,} / {final_count:,} (unchanged).\n'''
REPORT.write_text(report,encoding='utf-8')
print('counts:',{'occupation_year':len(occ_rows),'pressure_year':len(prows),'sector_rows':len(sector_rows),'region_year':len(regional),'trend_rows':len(trend_rows),'source_view_rows':final_count,'matched_occ_codes':crosswalk,'matched_month_occ_rows':matched_cells})
print('top occupation 2025:',[(r['occupation_code'],r['occupation_name'],round(r['vacancies_mean_monthly_observed'] or 0)) for r in occ_top[:8]])
print('low ratios 2025:',[(r['occupation_code'],round(r['matched_unemployed_to_vacancy_ratio'],2),r['matched_months']) for r in pressure_low])
print('top regions 2025:',[(r['region_name'],round(r['mean_monthly_registered_vacancies_observed']) if r['mean_monthly_registered_vacancies_observed'] is not None else None,round(r['matched_unemployed_to_vacancy_ratio'],2) if r['matched_unemployed_to_vacancy_ratio'] is not None else None) for r in region_top])
print('top sectors 2025:',[(r['economic_sector'],r['job_vacancy_rate_pct']) for r in sector_top])
