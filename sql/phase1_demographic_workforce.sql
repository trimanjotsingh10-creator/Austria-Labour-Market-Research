-- Phase 1 extraction from the canonical 28-column complete-master view.
-- Source observations are retained; estimate flags are not discarded.

CREATE OR REPLACE TEMP VIEW p1_population AS
SELECT country_code, country_name, year, period, indicator_code, indicator_name,
       value, unit, frequency, age_group, sex, observation_type,
       comparability_status, source_provider, source_dataset_id, source_url
FROM complete_labour_market_data
WHERE indicator_code = 'population'
  AND source_dataset_id = 'demo_pjanbroad'
  AND country_code IN ('AT','DE','CH','EU27_2020')
  AND year BETWEEN 2015 AND 2025
  AND frequency = 'A' AND unit = 'Number' AND sex = 'T'
  AND age_group IN ('TOTAL','Y15-64','Y_GE65')
  AND observation_type IN ('Historical observation','Estimate')
  AND comparability_status = 'Within-source comparable';

CREATE OR REPLACE TEMP VIEW p1_migration AS
SELECT country_code, country_name, year, period, indicator_code, indicator_name,
       value, unit, frequency, age_group, sex, observation_type,
       comparability_status, source_provider, source_dataset_id, source_url
FROM complete_labour_market_data
WHERE indicator_code IN ('immigration','emigration')
  AND source_dataset_id IN ('migr_imm1ctz','migr_emi1ctz')
  AND country_code IN ('AT','DE','CH','EU27_2020')
  AND year BETWEEN 2015 AND 2024
  AND frequency = 'A' AND unit = 'persons' AND sex = 'T' AND age_group = 'TOTAL'
  AND observation_type IN ('Historical observation','Estimate')
  AND comparability_status = 'Within-source comparable';

CREATE OR REPLACE TEMP VIEW p1_workforce AS
SELECT country_code, country_name, year, period, indicator_code, indicator_name,
       value, unit, frequency, age_group, sex, observation_type,
       comparability_status, source_provider, source_dataset_id, source_url
FROM complete_labour_market_data
WHERE indicator_code IN ('employment_rate','labour_force_participation_rate','unemployment_rate')
  AND country_code IN ('AT','DE','CH','EU27_2020')
  AND year BETWEEN 2015 AND 2025 AND frequency = 'A' AND sex = 'T'
  AND comparability_status = 'Within-source comparable'
  AND observation_type IN ('Historical observation','Estimate')
  AND ((indicator_code = 'employment_rate' AND age_group = 'Y20-64'
          AND unit = 'Percentage of total population')
    OR (indicator_code = 'labour_force_participation_rate' AND age_group = 'Y20-64'
          AND unit = 'Percentage of total population')
    OR (indicator_code = 'unemployment_rate' AND age_group = 'Y15-74'
          AND unit = 'Percentage of population in the labour force'));
