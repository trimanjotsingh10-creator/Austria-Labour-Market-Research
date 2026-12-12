# Research data and access

## Canonical analytical dataset

The final Phase 1–4 analyses use the **complete master**, with **5,673,968 records, 94 indicators and 28 columns**. The matching Parquet file in the source project is 17,558,092 bytes. SHA-256 of that source Parquet, calculated during staging, is:

```text
a7cf39b80e53d87156b1c58f62c90be61bbb97411b45ab1ab954c1f6b6449463
```

The complete CSV and Parquet are not included. The complete mixed-source master contains OECD observations whose dataflow-specific and third-party redistribution conditions have not been verified, so the full master is not cleared for redistribution. WIFO-derived observations and analytical results are excluded from this public release; only a bibliographic acknowledgement is retained. The two AMS distributions used in Phase 2 are listed as CC BY 4.0 in their exact catalogue records (details below).

Do not redistribute the canonical Parquet or CSV unless every source's applicable redistribution conditions have been verified. Do not treat a checksum as a download link or permission to redistribute.

## Dataset versions

| Version | Size / indicators | Status |
|---|---:|---|
| Complete master | 5,673,968 records / 94 indicators | Canonical source for final Phase 1–4 findings; large CSV and Parquet are not staged pending rights clearance. |
| Earlier master | 1,879,348 records / 17 indicators | Historical run only. Its CSV/Parquet and associated category exports are not included. |

The authoritative build and validation metadata copied into `data/metadata/` describe the complete master. Historical run reports are under `reports/historical/` and are explicitly not the source of the final findings.

## Sources and license review

- Eurostat datasets are cited by dataset code in `metadata/source_registry.csv`. Eurostat authorizes reuse of its statistical data with source acknowledgement, subject to stated exceptions, including data identified as belonging to other sources. [Eurostat reuse policy](https://ec.europa.eu/eurostat/help/copyright-notice).
- Statistik Austria Open Data is published under CC BY 4.0 with attribution to Statistik Austria / data.statistik.gv.at. [Official terms](https://data.statistik.gv.at/web/?page=terms).
- AMS Österreich, **Offene Stellen nach Berufen - Bestand**: dataset `cfe25c2336d833e7e053c630070a709e`, distribution `OS_Berufs4Steller_RGS.csv`, [official download](https://www.arbeitsmarktdatenbank.at/opendata/OS_Berufs4Steller_RGS.csv), listed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.en) in the [data.gv.at catalogue record](https://www.data.gv.at/datasets/cfe25c2336d833e7e053c630070a709e?locale=de).
- AMS Österreich, **Arbeitslose nach Berufen, Nationalität - Bestand, Zugang, Abgang**: dataset `cfe2ff7e9ad53c1ee053c630070ab129`, distribution `AL_Berufe_Nationalitaet_RGS.csv`, [official download](https://www.arbeitsmarktdatenbank.at/opendata/AL_Berufe_Nationalitaet_RGS.csv), listed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.en) in the [data.gv.at catalogue record](https://www.data.gv.at/datasets/cfe2ff7e9ad53c1ee053c630070ab129?locale=de).
- AMS attribution required for those outputs: AMS Österreich; exact dataset title and ID; source link; CC BY 4.0 link; and a statement that the project aggregated or derived annual, regional, occupation and matched-cell results.
- WIFO numerical observations and derived results are omitted from the public materials. A bibliographic acknowledgement is retained in `../documentation/final_source_bibliography.md`; no WIFO raw data are included.
- OECD states that data may be subject to dataset-specific and third-party restrictions; check the source metadata for the relevant dataflow before redistribution. [OECD terms](https://www.oecd.org/en/about/terms-conditions.html).

This is a source inventory and rights status, not a blanket license for the combined master. The repository MIT license covers project-authored code only. It does not apply to third-party data, source-derived outputs or the research report.

## Obtaining the data after clearance

After rights are resolved, publish a versioned research-data release through an appropriate repository (preferably with a DOI) or controlled object storage. The release must include the exact Parquet file, checksum, schema, retrieval/build date, license/attribution and a version identifier. Update this file with the durable download URL and repeat the checksum verification. Avoid committing the 1.7 GB CSV to ordinary Git history.

The database initializer accepts an explicitly provided path:

```bash
python scripts/initialize_database.py \
  --parquet /path/to/approved/austria_labour_market_complete_master.parquet \
  --database database/austria_research.duckdb
```

No source snapshots are bundled in this staging tree. The metadata registry records publisher dataset IDs, URLs, retrieval dates and source-level raw-file checksums where available.
