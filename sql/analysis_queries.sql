-- All source observations are exposed by complete_labour_market_data; these analytical queries do not alter ingestion.

-- Demographic trends
SELECT country_code, year, period, indicator_code, age_group, sex, value, unit, observation_type, comparability_status FROM complete_labour_market_data WHERE indicator_code ILIKE '%population%' OR indicator_code ILIKE '%dependency%' ORDER BY country_code, year, period, indicator_code, age_group;

-- Employment and unemployment
SELECT country_code, year, period, indicator_code, age_group, sex, value, unit, frequency FROM complete_labour_market_data WHERE indicator_code ILIKE '%employment%' OR indicator_code ILIKE '%unemployment%' OR indicator_code ILIKE '%participation%' ORDER BY country_code, year, period, indicator_code;

-- Occupational vacancies and shortages
SELECT country_code, year, period, region_code, region_name, indicator_code, occupation_code, occupation_name, value, unit, classification_system FROM complete_labour_market_data WHERE indicator_code ILIKE '%vacan%' OR indicator_code ILIKE '%shortage%' ORDER BY country_code, year, period, region_code, occupation_code;

-- Education and skills
SELECT country_code, year, period, indicator_code, age_group, sex, education_level, value, unit, classification_system FROM complete_labour_market_data WHERE indicator_category ILIKE '%education%' OR indicator_category ILIKE '%skill%' OR indicator_code ILIKE '%education%' OR indicator_code ILIKE '%skill%' OR indicator_code='adult_learning_participation' ORDER BY country_code, year, period, indicator_code, education_level;

-- Wages and productivity
SELECT country_code, year, period, indicator_code, economic_sector, value, unit, observation_type, comparability_status FROM complete_labour_market_data WHERE indicator_code ILIKE '%wage%' OR indicator_code ILIKE '%compensation%' OR indicator_code ILIKE '%productiv%' OR indicator_code ILIKE '%gdp%' ORDER BY country_code, year, period, indicator_code, economic_sector;

-- Country comparisons, retaining original units/frequencies and comparability labels
SELECT country_code, country_name, year, period, indicator_code, indicator_name, value, unit, frequency, age_group, sex, observation_type, comparability_status, source_provider, source_dataset_id FROM complete_labour_market_data WHERE country_code IN ('AT','DE','CH','EU27_2020') ORDER BY indicator_code, year, period, country_code;
