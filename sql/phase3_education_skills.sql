-- Phase 3 queries. Connect to austria_research.duckdb read-only.
-- These temporary views select official historical observations and preserve native dimensions.

CREATE TEMP VIEW p3_education AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       age_group,sex,education_level,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,retrieval_date,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='educational_attainment'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND age_group='Y25-64' AND sex='T'
  AND classification_system='ISCED 2011'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p3_adult_learning AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       age_group,sex,education_level,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,retrieval_date,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='adult_learning_participation'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND age_group='Y25-64' AND sex='T' AND unit='percent'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p3_digital_skills AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       age_group,sex,education_level,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,retrieval_date,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code LIKE 'digital_skills_%'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='Digital Skills Indicator 2.0'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p3_labour_rates AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       age_group,sex,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code IN ('employment_rate','labour_force_participation_rate','unemployment_rate')
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND sex='T' AND comparability_status='Within-source comparable'
  AND ((indicator_code='employment_rate' AND age_group='Y20-64' AND unit='Percentage of total population')
    OR (indicator_code='labour_force_participation_rate' AND age_group='Y20-64' AND unit='Percentage of total population')
    OR (indicator_code='unemployment_rate' AND age_group='Y15-74' AND unit='Percentage of population in the labour force'));

CREATE TEMP VIEW p3_sector_employment AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       economic_sector,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='sector_employment'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND comparability_status='Within-source comparable'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='EMP_DC'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='THS_PER';

CREATE TEMP VIEW p3_sector_vacancy_rate AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       economic_sector,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='job_vacancy_rate'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND comparability_status='Within-source comparable'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='AVG_A'
  AND json_extract_string(methodology_notes,'$.source_dimensions.sizeclas.code')='TOTAL';

-- Descriptive observed-record AMS vacancy stock context: no absent office/occupation rows are filled.
CREATE TEMP VIEW p3_ams_vacancies_monthly AS
SELECT country_code,country_name,year,period,sum(value) AS observed_registered_vacancy_row_sum,
       count(*) AS source_rows,count(DISTINCT region_code) AS offices_observed,
       any_value(unit) AS unit,any_value(frequency) AS frequency,
       any_value(classification_system) AS classification_system,
       any_value(source_provider) AS source_provider,any_value(source_dataset_id) AS source_dataset_id,
       any_value(source_url) AS source_url
FROM complete_labour_market_data
WHERE indicator_code='registered_vacancies_stock' AND country_code='AT'
  AND year BETWEEN 2015 AND 2025 AND frequency='M'
GROUP BY country_code,country_name,year,period;
