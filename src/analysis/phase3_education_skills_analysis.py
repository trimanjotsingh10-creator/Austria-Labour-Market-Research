#!/usr/bin/env python3
"""Phase 3 descriptive education/skills analysis from the DuckDB view; DB connection read-only."""
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/'database/austria_research.duckdb'
SQL=ROOT/'sql/phase3_education_skills.sql'
TABLES=ROOT/'outputs/tables'; FIGURES=ROOT/'outputs/figures'; REPORT=ROOT/'reports/phase3_education_skills_analysis.md'
for p in (TABLES,FIGURES,REPORT.parent): p.mkdir(parents=True,exist_ok=True)
con=duckdb.connect(str(DB),read_only=True)
con.execute(SQL.read_text())
initial_count=con.execute('select count(*) from complete_labour_market_data').fetchone()[0]

def rows(view, order='country_code,year'):
 cur=con.execute(f'select country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,age_group,sex,education_level,economic_sector,occupation_code,classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,retrieval_date,methodology_notes from {view} order by {order}')
 cols=[x[0] for x in cur.description]
 return [dict(zip(cols,r)) for r in cur.fetchall()]

def get_education():
 cur=con.execute('select * from p3_education order by country_code,education_level,year')
 cols=[x[0] for x in cur.description]
 return [dict(zip(cols,r)) for r in cur.fetchall()]

def get_other(view, order='country_code,year,indicator_code'):
 cur=con.execute(f'select * from {view} order by {order}')
 cols=[x[0] for x in cur.description]
 return [dict(zip(cols,r)) for r in cur.fetchall()]

e= get_education(); adult=get_other('p3_adult_learning'); digital=get_other('p3_digital_skills')
labour=get_other('p3_labour_rates')
sector_emp=get_other('p3_sector_employment','country_code,year,economic_sector')
sector_vac=get_other('p3_sector_vacancy_rate','country_code,year,economic_sector')

# Original education categories are retained. Deltas use the same country and exact ISCED category.
eidx={(r['country_code'],r['education_level'],r['year']):r['value'] for r in e}
start_year={(r['country_code'],r['education_level']):min(y for c,l,y in eidx if c==r['country_code'] and l==r['education_level']) for r in e}
edu_header=['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','education_level','classification_system','observation_type','comparability_status','source_provider','source_dataset_id','source_url','retrieval_date','change_since_prior_year_pp','change_vs_first_observation_pp','change_vs_2015_pp','change_reference_year','methodology_notes']
edu_out=[]
for r in e:
 c,l,y=r['country_code'],r['education_level'],r['year']; prev=eidx.get((c,l,y-1)); first=start_year[(c,l)]
 r0=dict(r); r0['change_since_prior_year_pp']=r['value']-prev if prev is not None else None
 r0['change_vs_first_observation_pp']=r['value']-eidx[(c,l,first)]
 baseline=eidx.get((c,l,2015))
 r0['change_vs_2015_pp']=r['value']-baseline if baseline is not None else None
 r0['change_reference_year']=2015 if baseline is not None else first
 r0['methodology_notes']=r['methodology_notes']+'; Percentages and ISCED labels are the original Eurostat dimensions; categories may overlap (e.g. levels 3–8 aggregate).'
 edu_out.append(r0)

def write_csv(path,header,records):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=header,extrasaction='ignore');w.writeheader();w.writerows(records)
write_csv(TABLES/'phase3_education_trends.csv',edu_header,edu_out)

# Digital skill changes are reported between observed survey years, not annualized.
didx={(r['country_code'],r['indicator_code'],r['year']):r['value'] for r in digital}
dout=[]
for r in digital:
 prior_year=max((y for c,i,y in didx if c==r['country_code'] and i==r['indicator_code'] and y<r['year']),default=None)
 d=dict(r);d['previous_observation_year']=prior_year
 d['change_since_previous_observation_pp']=r['value']-didx[(r['country_code'],r['indicator_code'],prior_year)] if prior_year is not None else None
 d['change_period_years']=r['year']-prior_year if prior_year is not None else None
 d['methodology_notes']=r['methodology_notes']+'; Digital Skills Indicator 2.0; only survey years 2021, 2023, 2025 in current master; no age/sex breakdown in selected rows.'
 dout.append(d)
digital_header=['country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','classification_system','observation_type','comparability_status','source_provider','source_dataset_id','source_url','retrieval_date','previous_observation_year','change_since_previous_observation_pp','change_period_years','methodology_notes']
write_csv(TABLES/'phase3_digital_skills.csv',digital_header,dout)

# Public training table contains only comparable Eurostat adult-learning participation rates.
training=[]; prev_adult={}
for r in adult:
 d=dict(r)
 prev=prev_adult.get(r['country_code'])
 d.update(series_type='Adult learning participation rate',change_from_previous_period=(r['value']-prev['value']) if prev else None,
          change_unit='percentage points',previous_period=prev['period'] if prev else None,
          methodology_notes=r['methodology_notes']+'; Eurostat annual participation in education/training, ages 25–64; this is not an occupation-specific skill measure.')
 training.append(d);prev_adult[r['country_code']]=r

training.sort(key=lambda r:(r['country_code'],r['indicator_code'],r['frequency'],r['year'],r['period']))
training_header=['series_type','country_code','country_name','year','period','indicator_code','indicator_name','value','unit','frequency','age_group','sex','education_level','classification_system','observation_type','comparability_status','source_provider','source_dataset_id','source_url','retrieval_date','previous_period','change_from_previous_period','change_unit','methodology_notes']
write_csv(TABLES/'phase3_training_participation.csv',training_header,training)

# Alignment table is long-format and contextual: observations are not joined at individual or occupation level.
align=[]
def add_alignment(r,dimension,code,name,scope_note,**kwargs):
 align.append({'country_code':r.get('country_code'),'country_name':r.get('country_name'),'year':r.get('year'),'period':r.get('period'),
  'analysis_dimension':dimension,'dimension_code':code,'dimension_name':name,'indicator_code':r.get('indicator_code'),
  'indicator_name':r.get('indicator_name'),'value':r.get('value'),'unit':r.get('unit'),'frequency':r.get('frequency'),
  'age_group':r.get('age_group'),'sex':r.get('sex'),'education_level':r.get('education_level'),
  'economic_sector':r.get('economic_sector'),'occupation_code':r.get('occupation_code'),
  'classification_system':r.get('classification_system'),'source_provider':r.get('source_provider'),
  'source_dataset_id':r.get('source_dataset_id'),'source_url':r.get('source_url'),
  'source_title':('Offene Stellen nach Berufen - Bestand (OS_Berufs4Steller_RGS.csv); Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang (AL_Berufe_Nationalitaet_RGS.csv)' if r.get('source_provider')=='AMS' else ''),
  'source_license':('CC BY 4.0' if r.get('source_provider')=='AMS' else ''),
  'source_attribution':('AMS Österreich; monthly registered records summarized by project authors; CC BY 4.0.' if r.get('source_provider')=='AMS' else ''),
  'observation_type':r.get('observation_type'),'comparability_status':r.get('comparability_status'),
  'alignment_interpretation':scope_note,'methodology_notes':r.get('methodology_notes')})
for r in e:
 add_alignment(r,'Education level',r['education_level'],r['education_level'],'Country-year adult population composition; no sector or occupation matching.')
for r in adult:
 add_alignment(r,'Country-year','COUNTRY_YEAR','All sectors / adult learning','Aggregate participation; not linked to a specific job, industry, qualification level or person.')
for r in digital:
 add_alignment(r,'Country-year','COUNTRY_YEAR','All individuals / digital skills','Country-level digital skill percentage; no age/sex, sector, occupation or education cross-tab in these observations.')
for r in labour:
 add_alignment(r,'Country-year','COUNTRY_YEAR','All sectors / labour-market rate','Comparable country-year labour-market context; rate age ranges and denominators remain as sourced.')
for r in sector_emp:
 add_alignment(r,'NACE Rev. 2 sector',r['economic_sector'],r['economic_sector'],'Industry employment context; no education-specific or worker-level matching.')
for r in sector_vac:
 add_alignment(r,'NACE Rev. 2 sector',r['economic_sector'],r['economic_sector'],'Survey-based annual-average vacancy-rate context; not AMS registered vacancy stock; no education-specific matching.')
# Austria AMS vacancy stock: annual mean of monthly sums of observed source rows only.
ams=con.execute("""SELECT country_code,any_value(country_name),year,cast(year as varchar) period,
 avg(observed_registered_vacancy_row_sum),count(*) months_observed,
 any_value(source_provider),any_value(source_dataset_id),any_value(source_url),
 sum(source_rows) source_rows,avg(offices_observed) mean_offices_observed
 FROM p3_ams_vacancies_monthly GROUP BY country_code,year ORDER BY year""").fetchall()
for r in ams:
 code,name,year,period,value,nmonths,provider,dataset,url,nrows,noffices=r
 add_alignment({'country_code':code,'country_name':name,'year':year,'period':str(year),'indicator_code':'registered_vacancies_stock',
  'indicator_name':'Annual mean of monthly AMS registered-vacancy row sums (observed records)',
  'value':value,'unit':'observed-row sum of registered vacancies','frequency':'A','age_group':'','sex':'',
  'economic_sector':'','occupation_code':'','classification_system':'AMS4','observation_type':'Derived descriptive aggregate',
  'comparability_status':'Austria-only source-specific; administrative registered stock','source_provider':provider,
  'source_dataset_id':dataset,'source_url':'https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv','source_provider':provider,'source_title':'Offene Stellen nach Berufen - Bestand (OS_Berufs4Steller_RGS.csv)','source_license':'CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.en)','source_attribution':'AMS Österreich; monthly registered vacancy rows aggregated to annual observed-record means by project authors; CC BY 4.0.','methodology_notes':f'Mean of {nmonths} monthly sums of observed rows; average offices represented {noffices:.1f}; {nrows} source rows in period; absent combinations not filled with zero.'},
  'AMS registered occupations/offices','AT_ALL_RECORDED_CELLS','Observed AMS records',
  'Austria-only administrative vacancy series; incomplete if source cells are absent; not total vacancies.')
alignment_header=['country_code','country_name','year','period','analysis_dimension','dimension_code','dimension_name','indicator_code','indicator_name','value','unit','frequency','age_group','sex','education_level','economic_sector','occupation_code','classification_system','source_provider','source_dataset_id','source_url','source_title','source_license','source_attribution','observation_type','comparability_status','alignment_interpretation','methodology_notes']
write_csv(TABLES/'phase3_labour_market_alignment.csv',alignment_header,align)

# Extract descriptive country/year facts for report.
COUNTRIES={'AT':'Austria','DE':'Germany','CH':'Switzerland','EU27_2020':'EU-27'}
TERT='Tertiary education (levels 5-8)'
UPPER='Upper secondary and post-secondary non-tertiary education (levels 3 and 4)'
VOC='Upper secondary and post-secondary non-tertiary education - vocational (levels 35 and 45)'
GENERAL='Upper secondary and post-secondary non-tertiary education - general (levels 34 and 44)'
def edu_value(country,year,level):
 return next((r['value'] for r in e if r['country_code']==country and r['year']==year and r['education_level']==level),None)
def simple_value(rows,country,year,indicator):
 return next((r['value'] for r in rows if r['country_code']==country and r['year']==year and r['indicator_code']==indicator),None)

econ_lines=[]
for code,name in COUNTRIES.items():
 t0,t1=edu_value(code,2015,TERT),edu_value(code,2025,TERT)
 u0,u1=edu_value(code,2015,UPPER),edu_value(code,2025,UPPER)
 v0,v1=edu_value(code,2021,VOC),edu_value(code,2025,VOC)
 econ_lines.append(f'- **{name}:** tertiary attainment {t0:.1f}% → {t1:.1f}% ({t1-t0:+.1f} pp, 2015–2025); upper-secondary levels 3–4 {u0:.1f}% → {u1:.1f}% ({u1-u0:+.1f} pp); vocational ISCED 35/45 {v0:.1f}% → {v1:.1f}% ({v1-v0:+.1f} pp, 2021–2025).')
learn_lines=[]
for code,name in COUNTRIES.items():
 x0=simple_value(adult,code,2015,'adult_learning_participation');x1=simple_value(adult,code,2025,'adult_learning_participation')
 learn_lines.append(f'- **{name}:** {x0:.1f}% → {x1:.1f}% ({x1-x0:+.1f} pp, 2015–2025).')
dig_lines=[]
for code,name in COUNTRIES.items():
 x0=simple_value(digital,code,2021,'digital_skills_i_dsk2_bab');x1=simple_value(digital,code,2025,'digital_skills_i_dsk2_bab')
 ab0=simple_value(digital,code,2021,'digital_skills_i_dsk2_ab');ab1=simple_value(digital,code,2025,'digital_skills_i_dsk2_ab')
 dig_lines.append(f'- **{name}:** basic-or-above overall digital skills {x0:.2f}% → {x1:.2f}% ({x1-x0:+.2f} pp, 2021–2025); above-basic overall skills {ab0:.2f}% → {ab1:.2f}% ({ab1-ab0:+.2f} pp).')

# Sector vacancy rates top Austria 2025, exact annual-average rows only.
sv_at=[r for r in sector_vac if r['country_code']=='AT' and r['year']==2025]
sv_top=sorted(sv_at,key=lambda r:r['value'],reverse=True)[:5]
sector_lines=[f"- NACE **{r['economic_sector']}**: {r['value']:.1f}% survey vacancy rate." for r in sv_top]
# Austria sector employment largest 2025 non-total NACE entries.
se_at=[r for r in sector_emp if r['country_code']=='AT' and r['year']==2025 and r['economic_sector']!='TOTAL']
se_top=sorted(se_at,key=lambda r:r['value'],reverse=True)[:5]
sector_emp_lines=[f"- NACE **{r['economic_sector']}**: {r['value']:,.1f} thousand employed persons." for r in se_top]
# Austria adult learning / digital and aligned demand context.
a0=simple_value(adult,'AT',2015,'adult_learning_participation');a1=simple_value(adult,'AT',2025,'adult_learning_participation')
d0=simple_value(digital,'AT',2021,'digital_skills_i_dsk2_bab');d1=simple_value(digital,'AT',2025,'digital_skills_i_dsk2_bab')
ams_annual={r[2]:r[4] for r in ams}
# Count direct skill mismatch definitions in the view, not just the selected series.
mismatch_count=con.execute("""SELECT count(DISTINCT indicator_code) FROM complete_labour_market_data
 WHERE lower(indicator_code||' '||indicator_name) LIKE '%mismatch%'
 OR lower(indicator_code||' '||indicator_name) LIKE '%overqualif%'
 OR lower(indicator_code||' '||indicator_name) LIKE '%underqualif%'""").fetchone()[0]
final_count=con.execute('select count(*) from complete_labour_market_data').fetchone()[0]
con.close()
assert initial_count==final_count

# Figures: retain gaps where category/year is absent.
colors={'AT':'#b22222','DE':'#1f77b4','CH':'#2ca02c','EU27_2020':'#777777'}
fig,axs=plt.subplots(1,3,figsize=(15,4.8),constrained_layout=True)
for ax,level,title in zip(axs,[TERT,UPPER,VOC],['Tertiary attainment (ISCED 5–8)','Upper secondary (ISCED 3–4)','Vocational upper secondary (ISCED 35/45)']):
 for c,name in COUNTRIES.items():
  pts=sorted((r['year'],r['value']) for r in e if r['country_code']==c and r['education_level']==level)
  if pts: ax.plot([x for x,y in pts],[y for x,y in pts],marker='o',ms=3,color=colors[c],label=name)
 ax.set_title(title,fontsize=10);ax.set_xlabel('Year');ax.set_ylabel('Percent of ages 25–64');ax.grid(alpha=.25);ax.set_xticks(range(2015,2026,2))
axs[0].legend(frameon=False,fontsize=8)
fig.suptitle('Educational attainment shares, 2015–2025',fontsize=14,fontweight='bold')
fig.savefig(FIGURES/'phase3_education_trends.png',dpi=180);plt.close(fig)

fig,axs=plt.subplots(1,2,figsize=(12,4.8),constrained_layout=True)
for c,name in COUNTRIES.items():
 pts=sorted((r['year'],r['value']) for r in adult if r['country_code']==c)
 axs[0].plot([x for x,y in pts],[y for x,y in pts],marker='o',ms=3,color=colors[c],label=name)
axs[0].set_title('Adult learning participation (ages 25–64)');axs[0].set_xlabel('Year');axs[0].set_ylabel('Percent');axs[0].set_xticks(range(2015,2026,2));axs[0].grid(alpha=.25);axs[0].legend(frameon=False,fontsize=8)
for c,name in COUNTRIES.items():
 pts=sorted((r['year'],r['value']) for r in digital if r['country_code']==c and r['indicator_code']=='digital_skills_i_dsk2_bab')
 axs[1].plot([x for x,y in pts],[y for x,y in pts],marker='o',ms=4,color=colors[c],label=name)
axs[1].set_title('Basic-or-above overall digital skills');axs[1].set_xlabel('Survey year');axs[1].set_ylabel('Percent of individuals');axs[1].set_xticks([2021,2023,2025]);axs[1].grid(alpha=.25);axs[1].legend(frameon=False,fontsize=8)
fig.suptitle('Skills and learning indicators by country',fontsize=14,fontweight='bold')
fig.savefig(FIGURES/'phase3_skills_comparison.png',dpi=180);plt.close(fig)

report=f'''# Phase 3: Education and skills analysis\n\n## Questions and scope\n\nThis analysis describes adult educational attainment, adult learning participation, digital skills and selected labour-market indicators in Austria from 2015–2025. Germany, Switzerland and EU-27 appear only for indicators with compatible official definitions in the master database. It asks how the education mix changed, what training and digital skill measures exist, and whether aggregate skill indicators moved alongside employment and demand indicators. It does not assume education level is the same as occupational skill.\n\n## Indicator audit and definitions\n\nThe audited indicators were:\n\n- `educational_attainment` (Eurostat `edat_lfse_03`): annual percentages for ages `Y25-64`, sex `T`, classification `ISCED 2011`; four countries, 2015–2025. There are four levels each year from 2015–2020 and six from 2021–2025. The later breakdown adds general ISCED 34/44 and vocational ISCED 35/45. ISCED 0–2 denotes less than primary through lower-secondary; levels 3–4 upper-secondary/post-secondary non-tertiary; levels 5–8 tertiary. Aggregate levels 3–8 overlap component categories and are preserved as separate source observations.\n- `adult_learning_participation` (Eurostat `trng_lfse_01`): annual percent of people aged 25–64 participating in education/training, sex `T`; four countries, 2015–2025. It is a broad participation rate, not occupation-specific training.\n- Eight `digital_skills_*` indicators (Eurostat `isoc_sk_dskl_i21`): Digital Skills Indicator 2.0, annual observations for 2021, 2023 and 2025, across the four countries. Indicators cover overall basic-or-above, above-basic, no overall skills and five component domains. The selected records have no age- or sex-specific breakdown.\n- A source-specific unemployed-persons-in-training series is excluded from this public edition; its observations and calculations are not reproduced.\n- Labour-market context includes comparable Eurostat employment and participation rates (ages 20–64), unemployment rate (ages 15–74), NACE Rev. 2 sector employment (domestic concept, thousand persons) and annual-average survey job-vacancy rates. Austria’s AMS registered vacancies are included as contextual annual means of monthly sums of observed records only.\n\nThe education records contain only total sex and the single age band 25–64. Therefore attainment by age subgroups or sex is unavailable in this extract. The vocational attainment share describes the highest education category among adults, not participation in vocational education, apprenticeships, enrollment or training completion.\n\n## Methodology\n\nSQL extracts are saved in `sql/phase3_education_skills.sql`; the reproducible Python analysis, CSV generation, descriptive calculations and figures are in `src/analysis/phase3_education_skills_analysis.py`. DuckDB is opened read-only and only temporary query views are created. The source row count is checked before and after the run.\n\nEducation observations retain original ISCED labels and classifications. Changes are percentage-point differences within the same country and exact education category; vocational/general series use their first observed year (2021), because those categories are absent earlier. Digital skills changes are differences between observed survey years (2021, 2023, 2025), not annualized. Adult learning changes are annual percentage-point differences. No missing values are imputed.\n\nThe alignment table is a long-format contextual series table. It places education and skill observations alongside country-year labour-market and NACE observations without joining them as if they described the same people or jobs. Sector employment and vacancy rates retain NACE codes and their original units. AMS vacancy context is labelled an observed-record sum because absent office/occupation cells cannot safely be interpreted as zero. No correlation or causal model is estimated.\n\n## Descriptive findings\n\n### Educational attainment\n\n{chr(10).join(econ_lines)}\n\nFor Austria, the attainment mix shifted toward tertiary education over 2015–2025, while the percentage with upper-secondary/post-secondary non-tertiary education declined. The vocational ISCED 35/45 series is available only from 2021; its movement over 2021–2025 should not be extrapolated to the earlier decade. These are population composition shares, not measures of the qualifications demanded by particular occupations.\n\n### Adult learning and other training\n\n{chr(10).join(learn_lines)}\n\nThe excluded source-specific training series is not replaced by an estimate. The published training comparison covers the Eurostat adult-learning participation rate only.\n\n### Digital skills\n\n{chr(10).join(dig_lines)}\n\nAcross the recorded survey years, the basic-or-above overall digital-skills indicator rose in Austria, Germany and EU-27; Switzerland was near its 2021 level by 2025. These observations are aggregate population percentages, not skills assessments linked to workers, education levels or occupations. The indicator is observed only every two years in this extract.\n\n### Labour-market and sectoral context\n\nAustria’s annual mean observed AMS registered-vacancy row sum was {ams_annual.get(2019, float('nan')):,.0f} in 2019 and {ams_annual.get(2025, float('nan')):,.0f} in 2025, with a higher observed mean in 2022 ({ams_annual.get(2022, float('nan')):,.0f}). This administrative series is not total vacancy demand.\n\nThe highest annual-average Austrian survey vacancy rates in 2025 among the available NACE categories were:\n\n{chr(10).join(sector_lines)}\n\nThe largest 2025 Austrian NACE employment counts in the selected Eurostat series were:\n\n{chr(10).join(sector_emp_lines)}\n\nThese sector-level observations provide context on changing labour demand. The database does not break educational attainment or digital skills down by industry or occupation, so sector patterns cannot be attributed to the education profile of those workers. Overall education, adult learning and digital-skills series can be compared over shared years, but the time-series co-movement is descriptive and does not identify skills matching.\n\n## Labour-market alignment and mismatch measures\n\nThe database search found **{mismatch_count} direct indicator codes** containing qualification/skills-mismatch, overqualification or underqualification terms. It contains no direct qualification-mismatch rate, skills-shortage/mismatch survey, field-of-study-to-occupation matching, worker-level education/occupation link, occupation-required education level, or employer-rated skills-gap measure. Phase 2 AMS4 occupation data are not connected to education levels, and no supported crosswalk to ISCO is available.\n\nAccordingly, the analysis can describe aggregate attainment, training and digital-skills trends alongside employment, unemployment, sector employment and vacancy indicators. It cannot determine whether workers are overqualified, underqualified, mismatched to jobs, or whether a particular sector’s vacancies reflect skills gaps. Education attainment is a qualification measure; digital skills are a separate population indicator; neither is equivalent to occupational skill requirements.\n\n## International comparison\n\nThe selected Eurostat education, adult-learning, digital-skills, employment/unemployment and NACE series retain the same source definitions for AT, DE, CH and EU-27 where observations exist. Education is compared only for ages 25–64, total sex and ISCED 2011 categories. Digital-skills comparisons are restricted to 2021/2023/2025. AMS records are Austria-specific and are not compared internationally.\n\n## Limitations\n\n- Education lacks age-specific and sex-specific detail beyond the single 25–64 total-sex series. No cohort analysis is possible.\n- Vocational and general ISCED upper-secondary shares first appear in 2021. Earlier years have only the combined level 3–4 measure.\n- Education categories include overlapping aggregates; they must not be summed. Original source labels are preserved.\n- Adult learning is a broad participation rate and does not identify formal/informal type, field, occupation, employer training, duration or completion in this extract.\n- Digital skills are available only for three survey years, with no age/sex/education/occupation cross-tab in the selected data.\n- No WIFO-derived training values are included in the public analysis; the training table contains Eurostat adult-learning observations only.\n- NACE sector employment uses thousand persons and a domestic concept; vacancy rates are a distinct annual-average survey measure. They are not AMS registered vacancy counts.\n- Aggregate trends are subject to country composition, demographic and business-cycle confounding. No causal claims or person-level alignment conclusions are supported.\n- Missing data remain blank; the available series do not cover all dimensions requested.\n\n## Deliverables and validation\n\n- `outputs/tables/phase3_education_trends.csv`: {len(edu_out):,} source observations with same-category percentage-point changes.\n- `outputs/tables/phase3_digital_skills.csv`: {len(digital):,} source observations with changes between observed survey years.\n- `outputs/tables/phase3_training_participation.csv`: {len(training):,} Eurostat adult-learning participation observations.\n- `outputs/tables/phase3_labour_market_alignment.csv`: {len(align):,} contextual annual observations; no individual/occupation join.\n- Figures: `outputs/figures/phase3_education_trends.png`, `outputs/figures/phase3_skills_comparison.png`.\n- Source view count before/after read-only processing: {initial_count:,} / {final_count:,} (unchanged).\n'''
REPORT.write_text(report,encoding='utf-8')
print({'education_rows':len(edu_out),'digital_rows':len(digital),'training_rows':len(training),'alignment_rows':len(align),'source_rows':final_count,'direct_mismatch_indicator_codes':mismatch_count})
print('Austria tertiary 2015/2025',edu_value('AT',2015,TERT),edu_value('AT',2025,TERT))
print('Austria upper sec 2015/2025',edu_value('AT',2015,UPPER),edu_value('AT',2025,UPPER))
print('Austria vocational 2021/2025',edu_value('AT',2021,VOC),edu_value('AT',2025,VOC))
