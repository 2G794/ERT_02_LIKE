# 01_data_preparation

R scripts that build the analysis data from the cleaned data (`05_cleaned_data`, Python steps 01–06). Run them in order from the R project (`ERT_02_LIKE.Rproj`). All outputs are written to `06_Data_Analysis/02_output/`.

| Script | Reads | Writes | Used by |
|----|----|----|----|
| `01_prepare_records.R` | `05_cleaned_data/all_patent_records.csv` | `records.parquet`, `check_pub_before_app.csv` | step 02; the check list was used for the manual date review |
| `02_apply_date_corrections.R` | `records.parquet`, `01_raw_data/reviewed_inputs/23days_date_corrections.csv` | `records_corrected.parquet` | step 03 |
| `03_classify_applicants.R` | `records_corrected.parquet`, `05_cleaned_data/` (names, inventor and applicant Bezirke), `04_intermediate_data/04_historical_geography/entity_geography_evidence.csv` | `patents.parquet`, `inventor_bezirk.parquet` | step 04, **Milestone 2**, **Milestone 3** |
| `04_build_bezirk_data.R` | `patents.parquet`, `inventor_bezirk.parquet`, `01_raw_data/shape.zip` | `bezirk_year.parquet`, `bezirk_decade.parquet`, `bezirk_ipc_decade.parquet`, `bezirk_1989.gpkg` | **Milestone 2** |

## Files read by each milestone

| Milestone | Files in `02_output/` | Other files |
|----|----|----|
| Milestone 2 (`07_Milestones/Milestone2/Milestone-2.qmd`) | `patents.parquet`, `bezirk_decade.parquet`, `bezirk_ipc_decade.parquet`, `bezirk_year.parquet`, `bezirk_1989.gpkg` | – |
| Milestone 3 (`07_Milestones/Milestone3/Milestone-3.qmd`) | `patents.parquet`, `inventor_bezirk.parquet` | `05_cleaned_data/applicant_holder_county_to_modern_2025-12-31.csv` (applicant Bezirke, RQ3 table) |

Milestone 2 also writes `02_output/ipc_decade.csv` (patents by IPC section and decade).

To rebuild everything:

``` r
for (f in c("01_prepare_records", "02_apply_date_corrections", "03_classify_applicants",
            "04_build_bezirk_data")) {
  source(here::here("06_Data_Analysis/01_data_preparation", paste0(f, ".R")), local = new.env())
}
```
