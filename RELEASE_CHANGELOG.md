# Public release preparation changelog

Preparation was performed inside `github_release_staging/`. Original research files outside this staging directory were not modified, moved or deleted.

## Carried forward from the existing staging copy

- The 12 Phase 1–4 analytical CSV tables and eight project figures.
- Maintained analysis, processing, retrieval and SQL scripts; phase reports; methodology, source and quality documentation; complete-master metadata; historical reports and archive materials.
- The earlier 1,879,348-row / 17-indicator materials remain labeled as historical and are not presented as the evidence for final Phase 1–4 results.
- `STAGING_MANIFEST.csv` gives the path-by-path status of the retained, modified and newly created files.

## Existing staged files modified for this release

- `LICENSE_STATUS.md`
- `README.md`
- `data/README.md`
- `data/metadata/additional_retrieval_log_2026-12-12.json`
- `data/metadata/complete_master_build_summary_2026-12-12.json`
- `data/metadata/complete_master_raw_dataset_inventory.csv`
- `data/metadata/complete_master_retrieval_log_2026-12-12.json`
- `data/metadata/complete_master_validation_2026-12-12.json`
- `data/metadata/oecd_extended_retrieval_log_2026-12-12.json`
- `data/metadata/retrieval_log_official_sources_2026-12-12.json`
- `data/metadata/source_registry.csv`
- `documentation/data_dictionary.csv`
- `documentation/final_source_bibliography.md`
- `documentation/indicator_codes.txt`
- `documentation/release_validation.md`
- `outputs/figures/phase2_occupational_trends.png`
- `outputs/figures/phase2_regional_comparison.png`
- `outputs/tables/phase2_occupation_pressure.csv`
- `outputs/tables/phase2_occupational_trends.csv`
- `outputs/tables/phase2_regional_comparison.csv`
- `outputs/tables/phase3_labour_market_alignment.csv`
- `outputs/tables/phase3_training_participation.csv`
- `reports/complete_master_quality_report.md`
- `reports/final_research_paper.md`
- `reports/limitations_and_future_research.md`
- `reports/phase2_occupational_analysis.md`
- `reports/phase3_education_skills_analysis.md`
- `reports/phase4_economic_implications.md`
- `reports/research_methodology.md`
- `sql/phase3_education_skills.sql`
- `src/analysis/phase2_occupational_analysis.py`
- `src/analysis/phase3_education_skills_analysis.py`
- `src/analysis/phase4_economic_implications.py`
- `src/processing/build_complete_dictionary.py`
- `src/processing/build_complete_master.py`
- `src/processing/build_complete_metadata.py`
- `tests/test_release_artifacts.py`

Key changes include removing the five WIFO training rows and their change calculations; removing WIFO-specific record counts and inventory entries; omitting OECD-specific observation counts; adding AMS dataset titles, IDs, direct URLs, CC BY 4.0 links and transformation notes to relevant tables, figures and citations; and correcting release documentation.

## Newly created in this task

- `LICENSE` — MIT applies to project-authored source code only.
- `CITATION.cff` — citation metadata for the public research release.
- `report/Austria_Final_Report_Public.pdf` — 20-page PDF generated from the existing editable report and the eight staged figures. No original final PDF was found in the project directories.
- `scripts/build_public_report_pdf.py` — the PDF renderer.
- `RELEASE_CHANGELOG.md` — this change record.

## Removed from staging or excluded from the public tree

- Removed: `data/metadata/wifo_retrieval_log_2026-12-12.json`. No raw WIFO file was staged; WIFO numerical results and WIFO-specific counts are absent from public outputs and metadata. The bibliography retains a source acknowledgement.
- Excluded: the complete-master CSV (approximately 1.7 GB) and Parquet. OECD dataflow and third-party redistribution conditions remain unresolved.
- Excluded: source raw/processed data payloads, the local DuckDB database, local Python environments, vendored packages, credentials, caches and temporary downloads.
- OECD numerical observations are not distributed; OECD-specific row counts are omitted from public metadata.

## Validation and publication status

Six staged tests passed. The separate Parquet validator passed its five checks against the original local file (5,673,968 rows, 94 indicators, required schema, source traceability and valid geography codes). These checks confirm dataset identity and artifacts, not a clean-environment rerun of every Phase 1–4 workflow. See `documentation/release_validation.md`.

The GitHub repository has not been created, committed, pushed or published.
