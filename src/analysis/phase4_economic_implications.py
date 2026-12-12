#!/usr/bin/env python3
"""Phase 4 economic implications analysis using read-only SQL and the DuckDB master view."""
from __future__ import annotations
import csv, json, math
from collections import defaultdict
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/'database/austria_research.duckdb'; SQL=ROOT/'sql/phase4_economic_implications.sql'
TABLES=ROOT/'outputs/tables'; FIGURES=ROOT/'outputs/figures'; REPORT=ROOT/'reports/phase4_economic_implications.md'
for p in (TABLES,FIGURES,REPORT.parent):p.mkdir(parents=True,exist_ok=True)
COUNTRIES={'AT':'Austria','DE':'Germany','CH':'Switzerland','EU27_2020':'EU-27'}
con=duckdb.connect(str(DB),read_only=True);con.execute(SQL.read_text())
source_count_before=con.execute('select count(*) from complete_labour_market_data').fetchone()[0]

def view_rows(view,order='country_code,year'):
 cur=con.execute(f'select * from {view} order by {order}'); names=[x[0] for x in cur.description]
 return [dict(zip(names,r)) for r in cur.fetchall()]
prod=view_rows('p4_productivity_index');gdp=view_rows('p4_gdp');comp=view_rows('p4_compensation')
gva=view_rows('p4_gva','country_code,year,economic_sector');emp=view_rows('p4_sector_employment','country_code,year,economic_sector')
sprod=view_rows('p4_sector_productivity','country_code,year,economic_sector')
eshare=view_rows('p4_employment_share','country_code,year,economic_sector');gshare=view_rows('p4_gva_share','country_code,year,economic_sector')
vac=view_rows('p4_vacancy_rate','country_code,year,economic_sector')

def keyed(rows, fields): return {(tuple(r[f] for f in fields)):r for r in rows}
pidx=keyed(prod,['country_code','year']);gidx=keyed(gdp,['country_code','year']);cidx=keyed(comp,['country_code','year'])
sector_key=['country_code','year','economic_sector']
sg=keyed(gva,sector_key);se=keyed(emp,sector_key);sp=keyed(sprod,sector_key)
ses=keyed(eshare,sector_key);sgs=keyed(gshare,sector_key)
# Rate rows have the source's annual average (AVG_A), total size class, and NACE code.
sv=keyed(vac,sector_key)

# Core economy-wide productivity and real GDP, joined only on exact country-year.
productivity=[]
for c in COUNTRIES:
 years=sorted(y for cc,y in pidx if cc==c)
 for y in years:
  p=pidx[(c,y)];g=gidx.get((c,y));prevp=pidx.get((c,y-1));prev_g=gidx.get((c,y-1));basep=pidx.get((c,2015));baseg=gidx.get((c,2015))
  productivity.append({'country_code':c,'country_name':p['country_name'],'year':y,
   'real_labour_productivity_index':p['value'],'productivity_unit':p['unit'],
   'productivity_yoy_change_pct':100*(p['value']/prevp['value']-1) if prevp and prevp['value'] else None,
   'productivity_change_since_2015_pct':100*(p['value']/basep['value']-1) if basep else None,
   'gdp_real_chainlinked_2010_million_euro':g['value'] if g else None,
   'gdp_unit':g['unit'] if g else None,
   'gdp_yoy_change_pct':100*(g['value']/prev_g['value']-1) if g and prev_g and prev_g['value'] else None,
   'gdp_change_since_2015_pct':100*(g['value']/baseg['value']-1) if g and baseg and baseg['value'] else None,
   'productivity_source_provider':p['source_provider'],'productivity_source_dataset_id':p['source_dataset_id'],'productivity_source_url':p['source_url'],
   'gdp_source_provider':g['source_provider'] if g else None,'gdp_source_dataset_id':g['source_dataset_id'] if g else None,'gdp_source_url':g['source_url'] if g else None,
   'comparability_status':p['comparability_status'],'methodology_notes':'Real labour productivity per person index, 2020=100; GDP is chain-linked volume in 2010 million euros. Growth rates compare within-country consecutive observations; GDP levels are not compared as size-adjusted performance.'})
prod_header=['country_code','country_name','year','real_labour_productivity_index','productivity_unit','productivity_yoy_change_pct','productivity_change_since_2015_pct','gdp_real_chainlinked_2010_million_euro','gdp_unit','gdp_yoy_change_pct','gdp_change_since_2015_pct','productivity_source_provider','productivity_source_dataset_id','productivity_source_url','gdp_source_provider','gdp_source_dataset_id','gdp_source_url','comparability_status','methodology_notes']

def write_csv(file,header,rows):
 with file.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=header,extrasaction='ignore');w.writeheader();w.writerows(rows)
write_csv(TABLES/'phase4_productivity.csv',prod_header,productivity)

# Compensation is nominal national-accounts compensation per employee (D1_SAL_PER), not net wages.
wages=[]
for c in COUNTRIES:
 years=sorted(y for cc,y in cidx if cc==c)
 for y in years:
  r=cidx[(c,y)];prev=cidx.get((c,y-1));base=cidx.get((c,2020))
  wages.append({'country_code':c,'country_name':r['country_name'],'year':y,'compensation_per_employee_nominal':r['value'],'unit':r['unit'],'frequency':r['frequency'],
   'nominal_change_yoy_pct':100*(r['value']/prev['value']-1) if prev and prev['value'] else None,
   'nominal_compensation_index_2020_100':100*r['value']/base['value'] if base else None,
   'change_vs_2015_nominal_pct':100*(r['value']/cidx[(c,2015)]['value']-1) if (c,2015) in cidx else None,
   'source_provider':r['source_provider'],'source_dataset_id':r['source_dataset_id'],'source_url':r['source_url'],
   'observation_type':r['observation_type'],'comparability_status':r['comparability_status'],
   'methodology_notes':'Nominal compensation of employees per employee (Eurostat D1_SAL_PER), in euros. Includes compensation concept, not take-home pay; no CPI/deflator or sector dimension available in the project database.'})
wage_header=['country_code','country_name','year','compensation_per_employee_nominal','unit','frequency','nominal_change_yoy_pct','nominal_compensation_index_2020_100','change_vs_2015_nominal_pct','source_provider','source_dataset_id','source_url','observation_type','comparability_status','methodology_notes']
write_csv(TABLES/'phase4_wages_labour_costs.csv',wage_header,wages)

# Sector-level data joined only on exact country/year/NACE Rev.2 code.
all_keys=set(sg)|set(se)|set(sp)|set(ses)|set(sgs)|set(sv)
sector_rows=[]
for key in sorted(all_keys):
 c,y,s=key; a=sg.get(key);b=se.get(key);d=sp.get(key);e=ses.get(key);f=sgs.get(key);v=sv.get(key)
 def label(row):
  if not row:return None
  try:return json.loads(row['methodology_notes']).get('source_dimensions',{}).get('nace_r2',{}).get('label')
  except Exception:return None
 prev_key=(c,y-1,s)
 prev_g=sg.get(prev_key);prev_e=se.get(prev_key);prev_p=sp.get(prev_key);prev_v=sv.get(prev_key)
 sector_rows.append({'country_code':c,'country_name':(a or b or d or v or {}).get('country_name',COUNTRIES[c]),'year':y,'economic_sector':s,
  'sector_name':label(a or b or d or v),'classification_system':'NACE Rev. 2',
  'gross_value_added_real':a['value'] if a else None,'gross_value_added_unit':a['unit'] if a else None,
  'gross_value_added_yoy_change_pct':100*(a['value']/prev_g['value']-1) if a and prev_g and prev_g['value'] else None,
  'sector_employment':b['value'] if b else None,'sector_employment_unit':b['unit'] if b else None,
  'sector_employment_yoy_change_pct':100*(b['value']/prev_e['value']-1) if b and prev_e and prev_e['value'] else None,
  'real_gva_per_employed_person':d['value'] if d else None,'productivity_unit':d['unit'] if d else None,
  'productivity_yoy_change_pct':100*(d['value']/prev_p['value']-1) if d and prev_p and prev_p['value'] else None,
  'employment_share_pct':e['value'] if e else None,'value_added_share_pct':f['value'] if f else None,
  'job_vacancy_rate_annual_average_pct':v['value'] if v else None,
  'job_vacancy_rate_yoy_change_pp':v['value']-prev_v['value'] if v and prev_v else None,
  'gva_source_dataset_id':a['source_dataset_id'] if a else None,'gva_source_url':a['source_url'] if a else None,
  'employment_source_dataset_id':b['source_dataset_id'] if b else None,'employment_source_url':b['source_url'] if b else None,
  'productivity_source_dataset_id':d['source_dataset_id'] if d else None,'productivity_source_url':d['source_url'] if d else None,
  'employment_share_source_dataset_id':e['source_dataset_id'] if e else None,'value_added_share_source_dataset_id':f['source_dataset_id'] if f else None,
  'vacancy_source_dataset_id':v['source_dataset_id'] if v else None,'vacancy_source_url':v['source_url'] if v else None,
  'methodology_notes':'NACE Rev. 2 exact-code join. GVA is chain-linked 2020 million euros; employment is domestic-concept thousand persons; productivity is GVA per employed person, not per hour; vacancy rate is Eurostat annual-average survey rate (AVG_A, total size class), not AMS registered vacancies. No sector wages are available.'})
sector_header=['country_code','country_name','year','economic_sector','sector_name','classification_system','gross_value_added_real','gross_value_added_unit','gross_value_added_yoy_change_pct','sector_employment','sector_employment_unit','sector_employment_yoy_change_pct','real_gva_per_employed_person','productivity_unit','productivity_yoy_change_pct','employment_share_pct','value_added_share_pct','job_vacancy_rate_annual_average_pct','job_vacancy_rate_yoy_change_pp','gva_source_dataset_id','gva_source_url','employment_source_dataset_id','employment_source_url','productivity_source_dataset_id','productivity_source_url','employment_share_source_dataset_id','value_added_share_source_dataset_id','vacancy_source_dataset_id','vacancy_source_url','methodology_notes']
write_csv(TABLES/'phase4_sectoral_performance.csv',sector_header,sector_rows)

# Independently recompute existing derived ratios/shares from source observations for validation.
errors=[]
for key,p in sp.items():
 a=sg.get(key);b=se.get(key)
 if a and b and b['value']:
  err=abs(p['value']-a['value']/b['value']);errors.append(err)
prod_formula_max=max(errors,default=0)
# Shares recomputed using same-country/year TOTAL rows and source numerator.
share_errors=[]
for group,metric,totals in [(ses,se, se),(sgs,sg,sg)]:
 for key,r in group.items():
  c,y,s=key; total=metric.get((c,y,'TOTAL')); num=metric.get(key)
  if total and num and total['value']:
   share_errors.append(abs(r['value']-num['value']/total['value']*100))
share_formula_max=max(share_errors,default=0)

# Sector demand/productivity/value-added co-movement: common 2019-to-2024 span and same NACE codes.
# Use broad disjoint NACE groups only; exclude TOTAL and overlapping aggregates.
BROAD=['A','B-E','F','G-I','J','K','L','M_N','O-Q','R-U']
analysis_year=2024
pressure_assoc={}
for c in COUNTRIES:
 pairs=[]
 for s in BROAD:
  v24=sv.get((c,analysis_year,s));g19=sg.get((c,2019,s));g24=sg.get((c,analysis_year,s));p19=sp.get((c,2019,s));p24=sp.get((c,analysis_year,s));e19=se.get((c,2019,s));e24=se.get((c,analysis_year,s))
  if all(x is not None for x in (v24,g19,g24,p19,p24,e19,e24)) and g19['value'] and p19['value'] and e19['value']:
   pairs.append({'sector':s,'vacancy_rate':v24['value'],'gva_growth':100*(g24['value']/g19['value']-1),'prod_growth':100*(p24['value']/p19['value']-1),'employment_growth':100*(e24['value']/e19['value']-1)})
 def corr(a,b):
  if len(a)<3:return None
  ma=sum(a)/len(a);mb=sum(b)/len(b);den=(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))**.5
  return sum((x-ma)*(y-mb) for x,y in zip(a,b))/den if den else None
 pressure_assoc[c]={'n':len(pairs),'corr_vacancy_gva_growth':corr([x['vacancy_rate'] for x in pairs],[x['gva_growth'] for x in pairs]),
  'corr_vacancy_productivity_growth':corr([x['vacancy_rate'] for x in pairs],[x['prod_growth'] for x in pairs]),
  'corr_vacancy_employment_growth':corr([x['vacancy_rate'] for x in pairs],[x['employment_growth'] for x in pairs]),'pairs':pairs}

# Read-only integrity checks and exact coverage inventory.
source_count_after=con.execute('select count(*) from complete_labour_market_data').fetchone()[0]
coverage=con.execute("""select indicator_code,country_code,min(year),max(year),count(*) from complete_labour_market_data
 where indicator_code in ('real_labour_productivity_index','gdp','compensation_per_employee','gross_value_added_sector','sector_employment','real_gva_per_employed_person','job_vacancy_rate')
 group by 1,2 order by 1,2""").fetchall()
missing_cost_series=con.execute("""select count(distinct indicator_code) from complete_labour_market_data
 where lower(indicator_code||' '||indicator_name) like '%labour cost index%'
 or lower(indicator_code||' '||indicator_name) like '%unit labour cost%'
 or lower(indicator_code||' '||indicator_name) like '%price deflator%'
 or lower(indicator_code||' '||indicator_name) like '%hicp%'
 or lower(indicator_code||' '||indicator_name) like '%consumer price index%'""").fetchone()[0]
con.close()
assert source_count_before==source_count_after

# Visuals: comparable aggregate index/volume growth, and Austrian NACE demand vs real trends.
colors={'AT':'#b22222','DE':'#1f77b4','CH':'#2ca02c','EU27_2020':'#777777'}
fig,axs=plt.subplots(1,2,figsize=(12,4.8),constrained_layout=True)
for c,n in COUNTRIES.items():
 rs=[r for r in productivity if r['country_code']==c]
 axs[0].plot([r['year'] for r in rs],[r['real_labour_productivity_index'] for r in rs],marker='o',ms=3,label=n,color=colors[c])
axs[0].set_title('Real labour productivity per person');axs[0].set_ylabel('Index (2020=100)');axs[0].set_xlabel('Year');axs[0].grid(alpha=.25);axs[0].set_xticks(range(2015,2026,2));axs[0].legend(frameon=False,fontsize=8)
for c,n in COUNTRIES.items():
 rs=[r for r in productivity if r['country_code']==c and r['gdp_real_chainlinked_2010_million_euro'] is not None]
 base=next((r['gdp_real_chainlinked_2010_million_euro'] for r in rs if r['year']==2015),None)
 if base: axs[1].plot([r['year'] for r in rs],[100*r['gdp_real_chainlinked_2010_million_euro']/base for r in rs],marker='o',ms=3,label=n,color=colors[c])
axs[1].set_title('Real GDP volume (2015=100)');axs[1].set_ylabel('Index');axs[1].set_xlabel('Year');axs[1].grid(alpha=.25);axs[1].set_xticks(range(2015,2026,2));axs[1].legend(frameon=False,fontsize=8)
fig.suptitle('Productivity and real GDP comparison',fontsize=14,fontweight='bold');fig.savefig(FIGURES/'phase4_productivity_comparison.png',dpi=180);plt.close(fig)

atpairs=pressure_assoc['AT']['pairs']
fig,axs=plt.subplots(1,2,figsize=(12,5),constrained_layout=True)
for ax,metric,label in [(axs[0],'gva_growth','Real GVA change 2019–2024 (%)'),(axs[1],'prod_growth','Real GVA per employed person change 2019–2024 (%)')]:
 for p in atpairs:
  ax.scatter(p['vacancy_rate'],p[metric],color='#b44745',s=38)
  ax.annotate(p['sector'],(p['vacancy_rate'],p[metric]),xytext=(4,3),textcoords='offset points',fontsize=8)
 ax.set_xlabel('2024 Eurostat annual-average job-vacancy rate (%)');ax.set_ylabel(label);ax.set_xlim(right=7.0);ax.grid(alpha=.25)
axs[0].set_title('Survey vacancy pressure and value added');axs[1].set_title('Survey vacancy pressure and productivity')
fig.suptitle('Austria NACE sectors — descriptive comparison (n='+str(len(atpairs))+')',fontsize=13,fontweight='bold')
fig.savefig(FIGURES/'phase4_sectoral_performance.png',dpi=180);plt.close(fig)

# Descriptive endpoint facts; no statistical or causal inference.
def val(rows,c,y,key):
 return next((r[key] for r in rows if r['country_code']==c and r['year']==y),None)
endpoint=[]
for c,n in COUNTRIES.items():
 p15=val(productivity,c,2015,'real_labour_productivity_index');p25=val(productivity,c,2025,'real_labour_productivity_index')
 g15=val(productivity,c,2015,'gdp_real_chainlinked_2010_million_euro');g25=val(productivity,c,2025,'gdp_real_chainlinked_2010_million_euro')
 w15=val(wages,c,2015,'compensation_per_employee_nominal');w25=val(wages,c,2025,'compensation_per_employee_nominal')
 endpoint.append({'country':n,'prod_start':p15,'prod_end':p25,'prod_change':100*(p25/p15-1),'gdp_change':100*(g25/g15-1),'comp_start':w15,'comp_end':w25,'comp_change':100*(w25/w15-1)})
# most and least productive sector 2024 AT, by derived sector value per employee
at24=[r for r in sector_rows if r['country_code']=='AT' and r['year']==2024 and r['economic_sector'] in BROAD and r['real_gva_per_employed_person'] is not None]
prod_top=sorted(at24,key=lambda r:r['real_gva_per_employed_person'],reverse=True)[:3]
prod_low=sorted(at24,key=lambda r:r['real_gva_per_employed_person'])[:3]
# Highest vacancy rates and sectoral outcomes 2024 Austria
vac24=[r for r in sector_rows if r['country_code']=='AT' and r['year']==2024 and r['economic_sector'] in BROAD and r['job_vacancy_rate_annual_average_pct'] is not None]
rate_top=sorted(vac24,key=lambda r:r['job_vacancy_rate_annual_average_pct'],reverse=True)[:5]
# Direct formula cross-checks and output counts.
validation={'productivity_formula_rows_checked':len(errors),'productivity_formula_max_abs_error':prod_formula_max,
 'sector_share_formula_rows_checked':len(share_errors),'sector_share_formula_max_abs_error':share_formula_max,
 'source_view_rows_before':source_count_before,'source_view_rows_after':source_count_after}

# Country-level descriptive summary.
prod_lines=[]; wage_lines=[]
for x in endpoint:
 prod_lines.append(f"- **{x['country']}:** real labour productivity index {x['prod_start']:.1f} (2015) to {x['prod_end']:.1f} (2025), a {x['prod_change']:+.1f}% change; real GDP volume changed {x['gdp_change']:+.1f}% over 2015–2025.")
 wage_lines.append(f"- **{x['country']}:** nominal compensation per employee rose from €{x['comp_start']:,.0f} to €{x['comp_end']:,.0f} ({x['comp_change']:+.1f}%) over 2015–2025; this is nominal and not adjusted for inflation or purchasing power.")
sector_corr_lines=[]
for c,n in COUNTRIES.items():
 q=pressure_assoc[c]
 def fmt(z):return 'not calculated' if z is None else f'{z:+.2f}'
 sector_corr_lines.append(f"- **{n}** (n={q['n']} broad NACE sectors): vacancy-rate / 2019–2024 real GVA-growth correlation {fmt(q['corr_vacancy_gva_growth'])}; vacancy-rate / productivity-growth correlation {fmt(q['corr_vacancy_productivity_growth'])}; vacancy-rate / employment-growth correlation {fmt(q['corr_vacancy_employment_growth'])}.")
sector_prod_lines=[f"- NACE {r['economic_sector']} ({r['sector_name']}): {r['real_gva_per_employed_person']:.1f} thousand chain-linked 2020 euros per employed person." for r in prod_top]
sector_vac_lines=[f"- NACE {r['economic_sector']} ({r['sector_name']}): job-vacancy rate {r['job_vacancy_rate_annual_average_pct']:.1f}%; 2019–2024 real GVA change {((r['gross_value_added_real']/sg[(r['country_code'],2019,r['economic_sector'])]['value']-1)*100):+.1f}% and real productivity change {((r['real_gva_per_employed_person']/sp[(r['country_code'],2019,r['economic_sector'])]['value']-1)*100):+.1f}%" for r in rate_top]

# Report tables and missing data detail.
report=f'''# Phase 4 — Economic implications and competitiveness\n\n## Scope and indicator audit\n\nThe existing DuckDB view was inspected before analysis. Only stored observations were used; no replacement series were downloaded. SQL runs on a read-only DuckDB connection and creates temporary views only.\n\n| Indicator | Dataset | Definition/unit | Coverage and comparability |\n|---|---|---|---|\n| `real_labour_productivity_index` | Eurostat `nama_10_lp_ulc` | Real labour productivity per person; index 2020=100 | AT, DE, CH, EU-27; annual 2015–2025; comparable |\n| `gdp` | Eurostat `nama_10_gdp` | GDP chain-linked volumes, 2010, million euros | AT, DE, CH, EU-27; annual 2015–2025; real volume |\n| `compensation_per_employee` | Eurostat `nama_10_lp_ulc` | Compensation per employee, nominal euros (`D1_SAL_PER`) | AT, DE, CH, EU-27; annual 2015–2025; comparable as nominal compensation |\n| `gross_value_added_sector` | Eurostat `nama_10_a64` | Gross GVA, chain-linked 2020 million euros (`B1G`), NACE Rev. 2 | AT, DE, EU-27 to 2025; CH through 2024 |\n| `sector_employment` | Eurostat `nama_10_a64_e` | Employment, domestic concept, thousand persons (`EMP_DC`), NACE Rev. 2 | AT, DE, CH, EU-27; annual 2015–2025 |\n| `real_gva_per_employed_person` | Derived in project master | Real GVA / domestic employment; thousand 2020 euros per employed person | Same NACE codes; AT, DE, EU-27 to 2025; CH through 2024 |\n| `job_vacancy_rate` | Eurostat `jvs_a_rate_r2` | Annual-average survey vacancy rate (`AVG_A`, size class TOTAL), percent, NACE Rev. 2 | Four groups; annual; source also has overlapping three-year-average values, excluded here |\n\nThe GDP volume series uses a 2010 reference, while sector GVA uses chain-linked 2020 euros. Their levels are not combined. The productivity index is used for country growth comparisons; GDP growth is calculated within each country. GDP levels are not treated as relative performance because they primarily reflect economy size.\n\nThe compensation series is national-accounts compensation of employees per employee, not take-home pay. It is nominal, in euros; Swiss values are not purchasing-power adjusted. No consumer-price deflator/HICP or real-wage series, labour-cost index/unit-labour-cost series, or sector-specific compensation series was found in the project database (matching indicator-code/name inventory: {missing_cost_series} direct deflator/cost-index indicators). No additional wage-amount measure suitable for the public analysis is available. As a result, wage growth below is nominal only.\n\nSector comparisons use exact matching NACE Rev. 2 codes and years. Broad non-overlapping groups `A`, `B-E`, `F`, `G-I`, `J`, `K`, `L`, `M_N`, `O-Q`, `R-U` are used for cross-sector demand correlations; `TOTAL` and overlapping aggregates are excluded from that calculation. Annual-average survey vacancies are not AMS registered vacancy stocks.\n\n## Methodology and validation\n\nReproducible SQL is in `sql/phase4_economic_implications.sql`; Python extraction, calculations, table/figure generation and validation are in `src/analysis/phase4_economic_implications.py`. Data are joined only on country, year and exact sector classification where applicable. Annual changes compare adjacent observations; endpoint changes use the same start/end years. No interpolation or imputation is used.\n\nThe master’s derived sector productivity was independently checked as `real GVA (million chain-linked 2020 euros) / domestic employment (thousand persons) = thousand euros per employed person`. {len(errors):,} overlapping sector observations were checked; maximum absolute difference was {prod_formula_max:.8g} thousand euros per employed person (small discrepancies reflect displayed value precision). Sector value-added and employment shares were also recomputed against same-country/year NACE totals: {len(share_errors):,} observations checked; maximum absolute difference {share_formula_max:.8g} percentage points.\n\n### Source view integrity\n\n- View rows before analysis: {source_count_before:,}\n- View rows after analysis: {source_count_after:,}\n- Result: unchanged; source database opened read-only.\n\n## Results\n\n### Productivity and economic performance\n\n{chr(10).join(prod_lines)}\n\nThe 2020=100 index indicates productivity growth relative to each series’ own base-year level. It does not compare productivity level across countries. Austria’s index can therefore be compared in growth terms with the other groups. The database contains no hourly productivity measure; both aggregate and sector productivity are per person employed.\n\n### Nominal compensation and labour costs\n\n{chr(10).join(wage_lines)}\n\nThe nominal changes cannot establish real purchasing-power gains. Inflation differences, exchange rates and employee composition are not controlled. No sector-specific wage measure is available, so compensation cannot be directly matched to sectors with high vacancy rates.\n\n### Sectoral value added, employment and productivity\n\nThe highest 2024 Austrian sector productivity values among the broad NACE groups were:\n\n{chr(10).join(sector_prod_lines)}\n\nThe high NACE L figure reflects real-estate-sector accounting and value added relative to its recorded employment; GVA per employee is not a direct measure of individual worker efficiency.\n\nThe highest 2024 Austrian annual-average survey vacancy rates and their 2019–2024 real sector trends were:\n\n{chr(10).join(sector_vac_lines)}.\n\nThe sector table reports annual real GVA, domestic employment, derived GVA per employed person, shares of total, and annual-average vacancy rates where present. NACE `TOTAL` overlaps the sector rows and must not be summed with them. Of 484 country-year-broad-NACE rows, 133 have no selected annual-average survey vacancy rate observation; these cells remain blank. In this version of the master, Swiss sector GVA and derived productivity stop in 2024; Swiss employment continues to 2025. The 2025 Swiss GVA/productivity cells remain blank.\n\n### Sector demand pressure and economic outcomes\n\nFor each country, we calculated descriptive cross-sector correlations across available broad NACE groups between the 2024 annual-average vacancy rate and 2019–2024 percentage changes in real GVA, real GVA per employed person, and employment:\n\n{chr(10).join(sector_corr_lines)}\n\nThese are small cross-sectional descriptions (at most ten sectors per country), not causal or inferential estimates. Sector differences in capital intensity, output prices, worker mix, vacancy coverage, and other factors are uncontrolled. No wage correlation is possible because compensation has no sector dimension. AMS occupational pressure also cannot be mapped directly to NACE industries in this dataset.\n\nThe leading Austrian 2024 survey-vacancy sectors do not by themselves establish shortages. The available sector series can show whether higher vacancy rates coincide with faster/slower GVA, employment or productivity changes, but cannot determine why those patterns occur or whether vacancies caused productivity or wage changes.\n\n## Competitiveness interpretation\n\nReal aggregate productivity and GDP volume provide a comparable view of output/per-person productivity and output growth. Austria’s relative performance is summarized in the country endpoint changes above; levels of the GDP aggregates are not ranked. Nominal compensation grew, but without inflation adjustment the real compensation position is unknown. Sector outcomes are heterogeneous, and a higher survey vacancy rate is not evidence that a sector’s productivity is suppressed or wages are elevated.\n\n## Gaps limiting conclusions\n\n- No real wage/compensation series, CPI/HICP or deflator in the local research database.\n- No labour-cost index or unit labour cost series was identified.\n- No sector-level wage/compensation series.\n- No hours-worked productivity series; productivity is per employed person.\n- No GDP-per-capita series in the selected data; GDP level comparisons are not size-adjusted.\n- Swiss sector value-added and productivity stop at 2024, preventing a four-economy sector comparison for 2025. The selected broad-sector table has 133 missing vacancy-rate slots; absence is retained rather than filled.\n- Eurostat annual survey vacancy coverage is not equivalent to AMS registered vacancies; AMS occupation codes lack a compatible NACE bridge here.\n- Correlations across ten broad sectors are descriptive and sensitive to sector definitions and omitted factors; no causal conclusion is supported.\n\n## Deliverables\n\n- `outputs/tables/phase4_productivity.csv`: {len(productivity):,} country-year rows.\n- `outputs/tables/phase4_wages_labour_costs.csv`: {len(wages):,} country-year nominal compensation rows.\n- `outputs/tables/phase4_sectoral_performance.csv`: {len(sector_rows):,} country-year-NACE rows, with unavailable values left blank.\n- Figures: `outputs/figures/phase4_productivity_comparison.png` and `outputs/figures/phase4_sectoral_performance.png`.\n'''
REPORT.write_text(report,encoding='utf-8')
print({'productivity_rows':len(productivity),'wage_rows':len(wages),'sector_rows':len(sector_rows),'source_rows_before_after':(source_count_before,source_count_after),'formula_checks':(len(errors),prod_formula_max,len(share_errors),share_formula_max)})
print('endpoints',endpoint)
print('AT vacancy/GVA sectors 2024',[(r['economic_sector'],r['job_vacancy_rate_annual_average_pct'],r['gross_value_added_yoy_change_pct'],r['productivity_yoy_change_pct']) for r in rate_top])
print('sector correlation', {c:{k:v for k,v in pressure_assoc[c].items() if k.startswith('corr') or k=='n'} for c in COUNTRIES})
