"""Normalize successfully retrieved Eurostat JSON-stat datasets to the project schema."""
from __future__ import annotations
import json
from datetime import date
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
COLS = ['country_code','country_name','year','period','indicator_code','indicator_name','indicator_category','value','unit','frequency','age_group','sex','economic_sector','occupation_code','occupation_name','region_code','region_name','classification_system','observation_type','source_provider','source_dataset_id','source_url','retrieval_date','observation_status','methodology_notes']
META = {
'demo_pjanbroad': ('population','Population on 1 January by broad age group and sex','persons'),
'une_rt_a': ('unemployment_rate','Unemployment rate','source-defined percentage'),
'lfsi_emp_a': ('employment_rate','Employment rate','source-defined percentage'),
'jvs_a_rate_r2': ('job_vacancy_rate','Job vacancy rate by NACE Rev. 2 activity','source-defined percentage'),
'edat_lfse_03': ('educational_attainment','Population by educational attainment level','source-defined'),
'nama_10_gdp': ('gdp','GDP and main components','source-defined'),
}

def labels(dim):
    cat=dim.get('category',{}); idx=cat.get('index',{})
    if isinstance(idx,dict): return {int(v): k for k,v in idx.items()}
    return {i:k for i,k in enumerate(idx)}

def parse(path):
    doc=json.loads(path.read_text(encoding='utf-8'))
    ids=doc['id']; sizes=doc['size']; dims=doc['dimension']
    maps={k:labels(dims[k]) for k in ids}
    rev={k:{v:i for i,v in m.items()} for k,m in maps.items()}
    ds=path.stem.split('_20')[0]
    if ds not in META: ds=path.stem
    code,name,unit=META.get(ds,('unknown',ds,'source-defined'))
    # JSON-stat uses row-major flattening and 0-based offsets.
    def decode(pos):
        ix=[]
        for size in reversed(sizes): ix.append(pos%size); pos//=size
        return list(reversed(ix))
    values=doc.get('value',{})
    if isinstance(values,list): items=enumerate(values)
    else: items=((int(k),v) for k,v in values.items())
    out=[]
    for offset,val in items:
        if val is None: continue
        coords=decode(offset); dims_val={ids[i]:maps[ids[i]].get(coords[i], '') for i in range(len(ids))}
        geo=dims_val.get('geo','')
        try: year=int(dims_val.get('TIME_PERIOD',''))
        except (ValueError,TypeError): year=None
        age=dims_val.get('age','')
        # Preserve original dimension codes in methodology notes; do not merge unlike classifications.
        row=dict.fromkeys(COLS,'')
        row.update(country_code=geo,country_name={'AT':'Austria','DE':'Germany','CH':'Switzerland','EU27_2020':'EU-27'}.get(geo,geo),year=year,period=str(year or ''),indicator_code=code,indicator_name=name,indicator_category='demographics' if ds=='demo_pjanbroad' else ('education_skills' if ds=='edat_lfse_03' else 'labour_market'),value=val,unit=unit,frequency='A',age_group=age,sex=dims_val.get('sex',''),economic_sector=dims_val.get('nace_r2',''),observation_type='Historical observation',source_provider='Eurostat',source_dataset_id=ds,source_url=f'https://ec.europa.eu/eurostat/databrowser/view/{ds}/default/table',retrieval_date=date.today().isoformat(),observation_status='observed',methodology_notes='Eurostat JSON-stat source dimensions retained in original codes; source flags available in raw payload.')
        out.append(row)
    return out

def main():
    final=ROOT/'data/final'; final.mkdir(parents=True,exist_ok=True)
    raw=ROOT/'data/raw/eurostat'
    rows=[]
    if raw.exists():
        for p in sorted(raw.glob('*.json')): rows.extend(parse(p))
    df=pd.DataFrame(rows,columns=COLS)
    # Outputs are deterministic and explicitly empty if no retrieval succeeded.
    df.to_csv(final/'austria_labour_market_master.csv',index=False)
    try: df.to_parquet(final/'austria_labour_market_master.parquet',index=False)
    except ImportError: (ROOT/'data/metadata/parquet_status.txt').write_text('Parquet not generated: install pyarrow from requirements.txt.\n')
    cats={'demographic_indicators':'demographics','labour_market_indicators':'labour_market','occupational_shortages':'occupational_shortages','education_skills_indicators':'education_skills','economic_indicators':'economic'}
    for filename,cat in cats.items():
        subset=df[df.indicator_category==cat] if len(df) else df
        subset.to_csv(final/f'{filename}.csv',index=False)
    return df
if __name__=='__main__': main()
