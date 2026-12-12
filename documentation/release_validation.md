# Public release validation status

## Data and source rights

- The canonical analytical source is identified locally as 5,673,968 rows and 94 indicators. The full CSV and Parquet are not included because redistribution conditions for the mixed-source master are unresolved.
- Public metadata omits WIFO-specific and OECD-specific observation counts. No raw WIFO file, WIFO observation or WIFO-derived calculation is included. The WIFO source is acknowledged in the bibliography only.
- The Phase 3 public training table contains 44 Eurostat adult-learning observations; the five WIFO rows and their period-change calculations were removed.
- AMS occupational vacancy (`Offene Stellen nach Berufen - Bestand`, `OS_Berufs4Steller_RGS.csv`, data.gv.at ID `cfe25c2336d833e7e053c630070a709e`) and registered-unemployment (`Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang`, `AL_Berufe_Nationalitaet_RGS.csv`, ID `cfe2ff7e9ad53c1ee053c630070ab129`) distributions are listed under CC BY 4.0. Relevant CSV rows, figures and report citations include the source URLs, license link and project transformations.
- OECD numerical observations and the complete master are withheld until the dataflow-specific and third-party redistribution conditions are verified.
- `report/Austria_Final_Report_Public.pdf` is generated from the editable `reports/final_research_paper.md` and the eight staged figures. The original project files outside staging remain unchanged.

## Checks completed

- Six staged tests passed. These include artifact counts, Phase 1 table sizes, the Eurostat-only Phase 3 training table, AMS attribution fields, canonical metadata, and a read-only Parquet check for 5,673,968 rows and 94 indicators.
- Python syntax checks passed for the Phase 2–3 scripts, complete-master processing scripts and public PDF generator.
- The portable Parquet validator passed all five checks on the local source Parquet: row count, indicator count, required columns, source traceability and geography codes. It observed 116 projection rows; it did not export or modify data.
- The public PDF is a 20-page A4 document generated from the Markdown source; the cover and chart attribution footers were visually inspected.
- Phase 1 output tables matched the reconstructed outputs by observation key and numeric value during staging. Phase 1 prose and figure regeneration were not reproduced.

## Not verified

- The Phase 2–4 analysis scripts have not been rerun end-to-end in a clean environment. The staged outputs are preserved, and their standalone citations were updated.
- Dependency installation in a fresh environment has not been verified. The Python 3.15.2 / DuckDB 2.0.1 versions reflect the local environment; the available Matplotlib environment was used to render the public PDF.
- The external Parquet check confirms row and indicator counts only. It does not independently regenerate or verify all phase results.
- No OECD source data or complete-master redistribution clearance is asserted.

## Remaining before a reproducible-project claim

- [ ] Install declared dependencies in a fresh documented environment.
- [ ] Initialize DuckDB from an approved local complete-master Parquet; verify the view and read-only behavior.
- [ ] Rerun Phase 1–4 extraction and calculations and compare all eligible tables and figures.
- [ ] Verify the PDF against the final public Markdown, all figures, source references and tables.
- [ ] Resolve OECD dataflow and third-party terms before distributing OECD observations or the complete master.
- [ ] Review repository license scope and publication metadata before making the repository public.

Until the clean-environment workflow is verified, describe the repository as a **public research release with staged analysis artifacts**, not a fully reproducible end-to-end project.
