-- Phase 2 extraction SQL. The persistent database connection is opened read-only.
-- Source rows are filtered by indicator and definitions; no missing combinations are zero-filled.

CREATE TEMP VIEW p2_vacancy_source AS
SELECT country_code, country_name, year, period, region_code, region_name,
       right(occupation_code, 4) AS occupation_code_norm,
       regexp_replace(occupation_name, '^B[0-9]{4} - ', '') AS occupation_name_norm,
       occupation_code AS source_occupation_code, occupation_name AS source_occupation_name,
       value, unit, frequency, classification_system, observation_type,
       comparability_status, source_provider, source_dataset_id, source_url, methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='registered_vacancies_stock' AND country_code='AT'
  AND year BETWEEN 2019 AND 2025 AND frequency='M' AND unit='vacancies'
  AND classification_system='AMS4' AND length(occupation_code)=5
  AND left(occupation_code,1)='B';

CREATE TEMP VIEW p2_unemployed_source AS
SELECT country_code, country_name, year, period, region_code, region_name,
       occupation_code AS occupation_code_norm, occupation_name AS occupation_name_norm,
       sex, nationality, value, unit, frequency, classification_system, observation_type,
       comparability_status, source_provider, source_dataset_id, source_url, methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='registered_unemployed_stock' AND country_code='AT'
  AND year BETWEEN 2019 AND 2025 AND frequency='M' AND unit='persons'
  AND classification_system='AMS4' AND length(occupation_code)=4 AND sex IN ('M','W');

-- Monthly stocks are summed only across rows that are actually present.
CREATE TEMP VIEW p2_vacancy_occ_region_month AS
SELECT year, period, region_code, any_value(region_name) AS region_name,
       occupation_code_norm, any_value(occupation_name_norm) AS occupation_name,
       sum(value) AS registered_vacancies_observed,
       count(*) AS source_rows
FROM p2_vacancy_source
GROUP BY year, period, region_code, occupation_code_norm;

CREATE TEMP VIEW p2_unemployed_occ_region_month AS
SELECT year, period, region_code, any_value(region_name) AS region_name,
       occupation_code_norm, any_value(occupation_name_norm) AS occupation_name,
       sum(value) AS registered_unemployed_observed,
       count(*) AS source_rows, count(DISTINCT (sex,nationality)) AS sex_nationality_groups_observed
FROM p2_unemployed_source
GROUP BY year, period, region_code, occupation_code_norm;

CREATE TEMP VIEW p2_vacancy_occupation_year AS
WITH m AS (
 SELECT year, period, occupation_code_norm, occupation_name,
        sum(registered_vacancies_observed) AS monthly_observed_stock,
        count(DISTINCT region_code) AS observed_offices,
        count(*) AS source_rows
 FROM p2_vacancy_occ_region_month
 GROUP BY year, period, occupation_code_norm, occupation_name
)
SELECT year, occupation_code_norm, occupation_name,
       avg(monthly_observed_stock) AS annual_mean_monthly_registered_vacancies,
       count(*) AS months_observed,
       avg(observed_offices) AS mean_offices_observed,
       sum(source_rows) AS source_rows
FROM m GROUP BY year, occupation_code_norm, occupation_name;

CREATE TEMP VIEW p2_unemployed_occupation_year AS
WITH m AS (
 SELECT year, period, occupation_code_norm, occupation_name,
        sum(registered_unemployed_observed) AS monthly_observed_stock,
        count(DISTINCT region_code) AS observed_offices,
        count(*) AS source_rows
 FROM p2_unemployed_occ_region_month
 GROUP BY year, period, occupation_code_norm, occupation_name
)
SELECT year, occupation_code_norm, occupation_name,
       avg(monthly_observed_stock) AS annual_mean_monthly_registered_unemployed,
       count(*) AS months_observed,
       avg(observed_offices) AS mean_offices_observed,
       sum(source_rows) AS source_rows
FROM m GROUP BY year, occupation_code_norm, occupation_name;

CREATE TEMP VIEW p2_matched_occ_month AS
SELECT v.year, v.period, v.region_code, v.occupation_code_norm, v.occupation_name,
       sum(v.registered_vacancies_observed) AS matched_registered_vacancies,
       sum(u.registered_unemployed_observed) AS matched_registered_unemployed,
       count(*) AS matched_office_occupation_cells
FROM p2_vacancy_occ_region_month v
JOIN p2_unemployed_occ_region_month u
  ON v.year=u.year AND v.period=u.period AND v.region_code=u.region_code
 AND v.occupation_code_norm=u.occupation_code_norm
 AND lower(trim(v.occupation_name))=lower(trim(u.occupation_name))
 AND u.sex_nationality_groups_observed=4
GROUP BY v.year,v.period,v.region_code,v.occupation_code_norm,v.occupation_name;

CREATE TEMP VIEW p2_pressure_occupation_year AS
SELECT year, occupation_code_norm, occupation_name,
       sum(matched_registered_vacancies) / count(DISTINCT period) AS matched_mean_monthly_registered_vacancies,
       sum(matched_registered_unemployed) / count(DISTINCT period) AS matched_mean_monthly_registered_unemployed,
       sum(matched_registered_unemployed) / nullif(sum(matched_registered_vacancies),0)
           AS matched_unemployed_to_vacancy_ratio,
       count(DISTINCT period) AS matched_months,
       sum(matched_office_occupation_cells) AS matched_office_occupation_month_cells
FROM p2_matched_occ_month
GROUP BY year,occupation_code_norm,occupation_name;

CREATE TEMP VIEW p2_matched_region_month AS
SELECT year,period,region_code,
       sum(matched_registered_vacancies) AS matched_registered_vacancies,
       sum(matched_registered_unemployed) AS matched_registered_unemployed,
       count(*) AS matched_office_occupation_cells
FROM p2_matched_occ_month GROUP BY year,period,region_code;

CREATE TEMP VIEW p2_vacancy_region_month AS
SELECT year,period,region_code,any_value(region_name) AS region_name,
       sum(value) AS observed_registered_vacancies,
       count(*) AS vacancy_source_rows,
       count(DISTINCT occupation_code_norm) AS vacancy_occupations_observed
FROM p2_vacancy_source GROUP BY year,period,region_code;

CREATE TEMP VIEW p2_unemployed_region_month AS
SELECT year,period,region_code,any_value(region_name) AS region_name,
       sum(value) AS observed_registered_unemployed,
       count(*) AS unemployed_source_rows,
       count(DISTINCT occupation_code_norm) AS unemployed_occupations_observed,
       count(DISTINCT (sex,nationality)) AS unemployed_sex_nationality_groups_observed
FROM p2_unemployed_source GROUP BY year,period,region_code;

CREATE TEMP VIEW p2_region_month AS
SELECT coalesce(v.year,u.year) AS year,coalesce(v.period,u.period) AS period,
       coalesce(v.region_code,u.region_code) AS region_code,
       coalesce(v.region_name,u.region_name) AS region_name,
       v.observed_registered_vacancies,v.vacancy_source_rows,
       u.observed_registered_unemployed,u.unemployed_source_rows,
       CASE WHEN v.region_code IS NOT NULL AND u.region_code IS NOT NULL
                  AND u.unemployed_sex_nationality_groups_observed=4 THEN true ELSE false END AS both_sources_observed
FROM p2_vacancy_region_month v FULL OUTER JOIN p2_unemployed_region_month u
  ON v.year=u.year AND v.period=u.period AND v.region_code=u.region_code;

CREATE TEMP VIEW p2_sector_vacancy_rate AS
SELECT country_code,country_name,year,economic_sector,value AS job_vacancy_rate_pct,
       unit,frequency,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='job_vacancy_rate' AND country_code IN ('AT','DE','CH','EU27_2020')
  AND year BETWEEN 2019 AND 2025 AND frequency='A'
  AND classification_system='NACE Rev. 2'
  AND comparability_status='Within-source comparable'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='AVG_A'
  AND json_extract_string(methodology_notes,'$.source_dimensions.sizeclas.code')='TOTAL';

CREATE TEMP VIEW p2_sector_employment AS
SELECT country_code,country_name,year,economic_sector,value AS sector_employment_thousand_persons,
       unit,frequency,classification_system,observation_type,comparability_status,
       source_provider,source_dataset_id,source_url,methodology_notes
FROM complete_labour_market_data
WHERE indicator_code='sector_employment' AND country_code IN ('AT','DE','CH','EU27_2020')
  AND year BETWEEN 2019 AND 2025 AND frequency='A'
  AND classification_system='NACE Rev. 2'
  AND comparability_status='Within-source comparable'
  AND json_extract_string(methodology_notes,'$.source_dimensions.na_item.code')='EMP_DC'
  AND json_extract_string(methodology_notes,'$.source_dimensions.unit.code')='THS_PER';
