import csv
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2];p=ROOT/'data/final/austria_labour_market_complete_master.csv';out=ROOT/'data/final/austria_labour_market_complete_master_data_dictionary.csv'
cols=[
('country_code','string','Official ISO alpha-2 code for countries; EU27_2020 denotes the Eurostat EU-27 aggregate.','AT; DE; CH; EU27_2020'),
('country_name','string','Human-readable country or aggregate label.','Austria; Germany; Switzerland; EU-27'),
('year','integer','Calendar year containing the source observation; for projection interval growth, the ending year.','2015–2070; indicator-specific'),
('period','string','Original observation period: annual year, quarter, month/date, or explicit projection interval.','A source period; e.g. 2024, 2024-Q4, 2024-01, 2025-2030'),
('region_code','string','Source regional identifier. AMS RGS codes are retained for regional administrative data.','Source-defined; blank where not applicable'),
('region_name','string','Source regional label associated with region_code.','Source-defined; blank where not applicable'),
('indicator_code','string','Stable indicator identifier; source-specific measures remain separate when definitions differ.','See indicator entries in this dictionary'),
('indicator_name','string','Readable source or derived indicator label.','Source-defined or formula-defined'),
('indicator_category','string','Analytical grouping; does not imply measurement equivalence.','demographics; labour_market; occupational_shortages; education_skills; economic'),
('value','numeric','Observed, projected, or explicitly derived numeric value. Missing markers are not replaced with zero.','Use unit column'),
('unit','string','Source-defined unit; derived values state their calculation unit.','Source-defined, not harmonized across all indicators'),
('frequency','string','Observation frequency, retained from source.','A annual; Q quarterly; M monthly'),
('age_group','string','Original source age code or readable age definition for a derived ratio.','Source-defined; e.g. Y15-64, Y_GE65'),
('sex','string','Source sex code.','T total; M male; F female; source codes retained'),
('economic_sector','string','Source NACE/activity code where present.','NACE Rev. 2 codes, AMS source values, or blank'),
('occupation_code','string','Source occupation code. AMS Berufs4Steller values are retained.','Source-defined'),
('occupation_name','string','Source occupation label.','Source-defined; no unsupported occupation crosswalk'),
('education_level','string','Readable educational attainment level from the source ISCED dimension when available.','ISCED label; blank when not applicable'),
('classification_system','string','Classification scheme/code family preserved for the observation.','NACE Rev. 2; ISCED 2011; AMS4; source-specific'),
('observation_type','string','Distinguishes historical/observed values, estimates and projections.','Historical observation; Observed; Estimate; Projection'),
('source_provider','string','Original provider name or documented abbreviation. AMS means AMS Austria.','AMS; Eurostat; OECD; Statistik Austria; Derived from Eurostat'),
('source_dataset_id','string','Provider dataset/table identifier; derived series identify their official input dataset IDs.','See source registry'),
('source_url','string','URL for the source dataset or official provider landing page. AMS rows use direct official distribution links recorded in source metadata.','HTTPS URL'),
('retrieval_date','date','Date raw source was retrieved.','ISO YYYY-MM-DD'),
('observation_status','string','Source flag or status, retained when available; derived and projected rows are labeled.','observed; derived; projected; source flags'),
('comparability_status','string','Concise statement on within-source harmonization or source-specific definitions.','Within-source comparable; Source-specific; derived formula note'),
('methodology_notes','string','Source flags/dimension metadata or formula and assumptions.','JSON-like source metadata or formula notes'),
('nationality','string','AMS unemployment source nationality category; raw label retained.','Source-defined; blank where not applicable'),
]
rows=[]
for name,typ,definition,allowed in cols: rows.append({'entry_type':'column','code_or_name':name,'definition':definition,'data_type':typ,'units_or_allowed_values':allowed,'sources_or_formula':''})
ind={}
with p.open(encoding='utf-8',newline='') as f:
 for r in csv.DictReader(f):
  if r.get('source_provider')=='WIFO': continue
  x=ind.setdefault(r['indicator_code'],{'names':set(),'units':set(),'providers':set(),'datasets':set(),'types':set(),'categories':set()})
  for key,col in [('names','indicator_name'),('units','unit'),('providers','source_provider'),('datasets','source_dataset_id'),('types','observation_type'),('categories','indicator_category')]:
   if r.get(col):x[key].add(r[col])
formulas={
'old_age_dependency_ratio':'Historical formula: population aged 65+ / population aged 15–64 × 100, same country/year and Eurostat source table.',
'old_age_dependency_ratio_projection':'Projection formula: BSL population aged 65+ / BSL population aged 15–64 × 100, same country/year.',
'working_age_population_growth_yoy':'Historical formula: (population ages 15–64 in year t / year t−1 − 1) × 100, using adjacent observed years only.',
'working_age_population_growth_projection_annualized':'Projection formula: ((projected working-age population at interval end / interval start)^(1/interval years) − 1) × 100; Eurostat BSL.',
'sector_employment_share':'Formula: activity employment / total employment × 100 using same country/year, domestic concept and NACE Rev. 2.',
'sector_value_added_share':'Formula: activity gross value added / total gross value added × 100 using same country/year and NACE Rev. 2.',
'real_gva_per_employed_person':'Formula: real chain-linked 2020 gross value added (million euros) / domestic employed persons (thousands), producing thousand 2020 euros per employed person; rounded to about five or six significant digits.',
}
for code,x in sorted(ind.items()):
 definition='; '.join(sorted(x['names']))
 notes=formulas.get(code,'Source observation. Original source definition, unit, frequency and dimensions are retained; no crosswalk is inferred.')
 rows.append({'entry_type':'indicator','code_or_name':code,'definition':definition,'data_type':'numeric','units_or_allowed_values':' | '.join(sorted(x['units'])),'sources_or_formula':notes+' Providers: '+', '.join(sorted(x['providers']))+'; dataset IDs: '+', '.join(sorted(x['datasets']))+'; observation types: '+', '.join(sorted(x['types']))})
fields=['entry_type','code_or_name','definition','data_type','units_or_allowed_values','sources_or_formula']
with out.open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
print('dictionary entries',len(rows),'indicator entries',len(ind))
