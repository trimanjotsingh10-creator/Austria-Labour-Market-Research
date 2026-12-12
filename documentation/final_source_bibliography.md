# Final source bibliography

The following links point to original statistical publishers and source datasets used in the Phase 1–4 analyses. Dataset codes are the Eurostat online data codes retained in the project metadata. Eurostat table links expose the publisher’s current dataset and metadata; values used in this synthesis are the project’s extracted observations and are not silently refreshed by these links. Access date for bibliography review: 12 December 2026.

## Eurostat

- Eurostat. **Population on 1 January by broad age group and sex** (`demo_pjanbroad`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/demo_pjanbroad/default/table?lang=en). Used for total, 15–64 and 65+ population stocks.
- Eurostat. **Employment and labour force by sex and age – annual data** (`lfsi_emp_a`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/lfsi_emp_a/default/table?lang=en). Used for employment and labour-force participation rates with matched age/sex dimensions.
- Eurostat. **Unemployment rates by sex, age and citizenship – annual data** (`une_rt_a`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table?lang=en). Used for the annual 15–74 unemployment rate.
- Eurostat. **Immigration by age and sex** (`migr_imm1ctz`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/migr_imm1ctz/default/table?lang=en). Used for recorded immigration flows.
- Eurostat. **Emigration by age and sex** (`migr_emi1ctz`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/migr_emi1ctz/default/table?lang=en). Used for recorded emigration flows.
- Eurostat. **Job vacancy statistics by NACE Rev. 2 activity – annual data** (`jvs_a_rate_r2`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/jvs_a_rate_r2/default/table?lang=en). Used for annual-average survey vacancy rates; distinct from registered AMS vacancies.
- Eurostat. **Population by educational attainment level, sex, age and labour status** (`edat_lfse_03`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_03/default/table?lang=en). Used for ISCED 2011 attainment shares.
- Eurostat. **Participation rate in education and training by sex, age and citizenship** (`trng_lfse_01`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/trng_lfse_01/default/table?lang=en). Used for adult learning participation.
- Eurostat. **Individuals’ level of digital skills (from 2021 onwards)** (`isoc_sk_dskl_i21`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/isoc_sk_dskl_i21/default/table?lang=en). Used for Digital Skills Indicator 2.0 population percentages.
- Eurostat. **Labour productivity and unit labour costs – annual data** (`nama_10_lp_ulc`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/nama_10_lp_ulc/default/table?lang=en). Used for real labour productivity index per person and nominal compensation per employee, selecting the separate source dimensions.
- Eurostat. **GDP and main components (output, expenditure and income)** (`nama_10_gdp`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table?lang=en). Used for chain-linked real GDP volume.
- Eurostat. **Gross value added and income A*64 industry breakdowns** (`nama_10_a64`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64/default/table?lang=en). Used for real sector GVA by NACE Rev. 2.
- Eurostat. **Employment by A*10 industry breakdowns** (`nama_10_a64_e`). [Data table](https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64_e/default/table?lang=en). Used for domestic-concept sector employment.

## Austrian administrative and research sources

- Arbeitsmarktservice Österreich (AMS). **Occupational vacancies by four-digit occupation and regional office** (`OS_Berufs4Steller_RGS.csv`; data.gv.at dataset `cfe25c2336d833e7e053c630070a709e`). [Official distribution](https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv); [data.gv.at catalogue record](https://www.data.gv.at/datasets/cfe25c2336d833e7e053c630070a709e?locale=de). Catalogue lists CC BY 4.0. Project-derived outputs aggregate observed monthly registered stocks by occupation/year and region.
- Arbeitsmarktservice Österreich (AMS). **Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang** (`AL_Berufe_Nationalitaet_RGS.csv`; data.gv.at dataset `cfe2ff7e9ad53c1ee053c630070ab129`). [Official distribution](https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv); [data.gv.at catalogue record](https://www.data.gv.at/datasets/cfe2ff7e9ad53c1ee053c630070ab129?locale=de). Catalogue lists CC BY 4.0. Project-derived matched-cell ratios use co-observed administrative records; they are not total vacancies or total unemployment. [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/deed.en).
- Österreichisches Institut für Wirtschaftsforschung (WIFO). **WIFO economic tables, table 12.1: Unemployed persons in training** (`WIFO_12.1`). [Official table workbook](https://www.wifo.ac.at/wp-content/uploads/wtabellen/e/12.1_e_out.xlsx). Consulted during the research but excluded from public numerical outputs; no observations or derived results are reproduced.

## OECD source inventory

- OECD. **Labour Force Statistics, participation rate dataflow** (`DSD_LFS@DF_IALFS_LF_WAP_Q`). [OECD SDMX API dataflow](https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_LF_WAP_Q,1.0/all?startPeriod=2015-Q1&endPeriod=2025-Q4&dimensionAtObservation=AllDimensions&format=csvfilewithlabels). These numerical observations are not included in the public analysis outputs or distributed dataset. Redistribution remains subject to dataflow-specific and third-party terms. [OECD terms](https://www.oecd.org/en/about/terms-conditions.html).

## Comparability and citation notes

International comparisons use Eurostat datasets only when source dimensions, period, units and definitions match. AMS records are Austria-only in this analysis. The WIFO citation acknowledges a source reviewed but excluded from public numerical results. Dataset-specific definitions, filters, units and coverage are documented in [`../reports/research_methodology.md`](../reports/research_methodology.md). The project’s generated phase tables are reproducibility artifacts, not substitutes for these original statistical sources.
