-- Phase 4 extracts; execute on a DuckDB read-only connection.
-- Definitions are filtered using source dimensions embedded in methodology_notes.

CREATE TEMP VIEW p4_productivity_index AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='real_labour_productivity_index'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND unit='index, 2020=100'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='RLPR_PER'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p4_gdp AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='gdp'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='B1GQ'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='CLV10_MEUR'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p4_compensation AS
SELECT country_code,country_name,year,period,indicator_code,indicator_name,value,unit,frequency,
       observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='compensation_per_employee'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND unit='Euro'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='D1_SAL_PER'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';

CREATE TEMP VIEW p4_gva AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='gross_value_added_sector'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='B1G'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='CLV20_MEUR'
  AND observation_type='Historical observation'
  AND comparability_status='Within-source comparable';

CREATE TEMP VIEW p4_sector_employment AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='sector_employment'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='EMP_DC'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='THS_PER'
  AND observation_type='Historical observation'
  AND comparability_status='Within-source comparable';

CREATE TEMP VIEW p4_sector_productivity AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='real_gva_per_employed_person'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND comparability_status LIKE 'Derived from same-country%';

CREATE TEMP VIEW p4_employment_share AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='sector_employment_share'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2';

CREATE TEMP VIEW p4_gva_share AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='sector_value_added_share'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2';

CREATE TEMP VIEW p4_vacancy_rate AS
SELECT country_code,country_name,year,period,economic_sector,value,unit,frequency,
       classification_system,observation_type,comparability_status,source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='job_vacancy_rate'
  AND country_code IN ('AT','DE','CH','EU27_2020') AND year BETWEEN 2015 AND 2025
  AND frequency='A' AND classification_system='NACE Rev. 2'
  AND economic_sector IN ('TOTAL','A','B-E','F','G-I','J','K','L','M_N','O-Q','R-U')
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='AVG_A'
  AND json_extract_string(methodology_notes,'$.source_dimensions.sizeclas.code')='TOTAL'
  AND comparability_status='Within-source comparable'
  AND observation_type='Historical observation';
