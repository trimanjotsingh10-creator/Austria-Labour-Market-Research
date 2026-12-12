# Austria's Labour Market in Transition

**Research period:** primarily 2015–2025 (indicator-specific gaps and shorter coverage are documented).

[Download the public research report (PDF)](report/Austria_Final_Report_Public.pdf).

**Research focus:** demographic ageing, labour demand, education and skills, and economic performance in Austria, with Germany, Switzerland and EU-27 comparisons only where definitions are comparable.

## Research question and objectives

How is demographic ageing changing Austria’s labour supply and labour-market pressures, what evidence is available on occupational demand and skills alignment, and what do the observed trends imply for economic performance?

The four phases describe (1) population and workforce trends; (2) Austrian registered vacancies and unemployment by occupation and region; (3) education, adult learning and aggregate digital skills; and (4) productivity, nominal compensation, GDP and sectoral performance. Phase 5 synthesizes those findings.

## Main findings

- Austria’s population aged 65+ grew 17.4% from 2015 to 2025; the 15–64 population grew 4.3%. Employment and participation rates also rose over those endpoints.
- AMS-registered vacancy stocks peaked in the selected series in 2022 and were lower in 2025. The records identify localized pressure but do not establish persistent economy-wide shortages.
- Aggregate education and digital-skills measures changed over time, but direct worker-to-job skills mismatch was not measured.
- Austria’s real productivity index rose 2.0% from 2015 to 2025, below the EU-27 and Switzerland in the selected comparable index series. These descriptive comparisons do not establish causal effects.

See the final paper and Phase 1–4 reports for definitions, evidence and limitations. Observed, derived and interpreted results are distinguished in the reports.

## Data and sources

The final analyses use the **canonical complete master** (5,673,968 rows, 94 indicators), not the historical 1,879,348-row/17-indicator master. Public-safe complete-master build and validation metadata and a source registry are staged; restricted-source row counts are omitted. The Parquet itself is not included pending the rights clearance described in [`data/README.md`](data/README.md). The 1.7 GB CSV is not copied.

Public analytical outputs use Eurostat and AMS Austria. The local canonical master also includes sources whose observations are not redistributed here; OECD source-level reuse conditions remain under review. A bibliographic acknowledgement for the excluded WIFO series is retained in `documentation/final_source_bibliography.md`. Eligible dataset identifiers and source URLs are documented in the source registry and bibliography. AMS registered measures are Austrian administrative counts; Eurostat survey vacancy rates are distinct. Country comparisons retain original age, unit, frequency and classification definitions.

## Methodology

The phase scripts use SQL extraction and Python descriptive calculations/visualization against the DuckDB view `complete_labour_market_data`. Phase 2–4 use their paired SQL and Python scripts. Phase 1 transformations were reconstructed from its report, source table and 340/132-row output tables. The staged Phase 1 tables matched rebuilt outputs by observation key and numeric value; report prose and figure regeneration were not rebuilt. Analyses not rerun in a clean environment are identified in `documentation/release_validation.md`.

The public master-building scripts omit WIFO ingestion, and the full canonical mixed-source master is not part of this release. Running the phase scripts requires a separately obtained, rights-cleared local dataset.

The analysis is descriptive. It does not infer causation, equate registered vacancies with all vacancies, treat vacancies alone as proof of shortage, or claim direct skills mismatch has been measured.

## Project structure

```text
src/analysis/       Phase 1–4 analysis scripts
src/processing/     complete-master processing and metadata scripts
src/retrieval/      official-source retrieval scripts
scripts/            DuckDB initialization, Parquet validation and public PDF generation
sql/                Phase 1–4 and exploratory SQL
data/metadata/      public source registry and sanitized build metadata
documentation/      dictionary, methods, bibliography and validation
outputs/tables/     12 phase CSV tables
outputs/figures/    8 phase figures, with AMS attribution embedded in the two AMS charts
report/             revised public PDF edition
reports/            phase reports and final synthesis
reports/historical/ earlier-run reports, explicitly not final evidence
archive/            older pipeline/test files, historical only
tests/              staged artifact and external-dataset checks
```

## Environment and setup

The staging checks used Python **3.15.2** and DuckDB **2.0.1**. A fresh installation of all declared dependencies and full clean-checkout reproduction have **not yet been verified**; dependency installation could not be confirmed in this network-restricted runtime. The project should only be called fully reproducible after the acceptance checklist in `documentation/release_validation.md` is completed.

From the repository root, after obtaining the approved Parquet separately:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/initialize_database.py
python -m src.analysis.phase1_demographic_analysis
python -m src.analysis.phase2_occupational_analysis
python -m src.analysis.phase3_education_skills_analysis
python -m src.analysis.phase4_economic_implications
python scripts/build_public_report_pdf.py
python -m unittest discover -s tests -v
```

If the approved Parquet is stored outside the default `data/` path, pass `--parquet` to the database initializer and set `AUSTRIA_COMPLETE_PARQUET` for the integration test. Database initialization checks the expected row and indicator counts. The initializer and Phase 1 script are staged; Phase 1’s tables were matched by observation key and numeric value, but figures and a clean-environment rebuild remain unverified.

## Limitations

AMS occupation codes are not internationally comparable in this project; its vacancy and registered-unemployment stocks do not measure all vacancies or all unemployed people. Digital skills and educational attainment are aggregate indicators, not worker-to-job alignment measures. Wages are nominal compensation per employee; sector productivity is GVA per employed person, not per hour. Some source series are missing or end in 2024. See `reports/limitations_and_future_research.md`.

## Author and citation

Project author: GitHub account [`trimanjotsingh10-creator`](https://github.com/trimanjotsingh10-creator). Citation metadata is in [`CITATION.cff`](CITATION.cff).

## Historical runs and data rights

The public report PDF is generated from the editable `reports/final_research_paper.md` source and the staged figures. Reports and code for the earlier 17-indicator master are explicitly archived. Its master files are not staged. The canonical full master remains withheld while OECD dataflow and third-party redistribution conditions remain unresolved. WIFO-derived numerical results are excluded from the public materials. The MIT license in `LICENSE` applies to project-authored source code only. Third-party data, source-derived outputs and the report are not relicensed by it; see `LICENSE_STATUS.md` and `data/README.md`.
