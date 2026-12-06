# Where and when did the GDR invent?

Empirical Research Task (TU Dresden), supervisor: Marta Bernardi. Author: Like He.

The project describes where and when inventions were made in the GDR between 1950 and 1990, using the Comprehensive Patent Database of the GDR (Hipp et al. 2024, GESIS, <https://doi.org/10.7802/2448>, downloaded October 2026). The work has three stages:

1.  **Data cleaning (Python, `03_Code_Cleaned`)**: extracts inventors, applicants and their places from the patent texts and matches them to 1989 Bezirke and 2025 municipalities. Results in `05_cleaned_data`.
2.  **Data preparation (R, `06_Data_Analysis`)**: applies the manual date corrections, classifies applicants and builds the analysis data in `06_Data_Analysis/02_output/`.
3.  **Reporting (Quarto, `07_Milestones`)**: renders the milestone documents.

## Quick start: replicate the analysis

The rendered milestones only need the files in `06_Data_Analysis/02_output/`. To rebuild everything, run the Python steps first (see below), then open `ERT_02_LIKE.Rproj` in RStudio and run in the console:

``` r
renv::restore()   # install the package versions in renv.lock

for (f in c("01_prepare_records", "02_apply_date_corrections", "03_classify_applicants",
            "04_build_raw_records", "05_build_bezirk_data")) {
  source(here::here("06_Data_Analysis/01_data_preparation", paste0(f, ".R")), local = new.env())
}

quarto::quarto_render(here::here("07_Milestones/Milestone2/Milestone-2.qmd"))
quarto::quarto_render(here::here("07_Milestones/Milestone3/Milestone-3.qmd"))
```

| R step | What it does | Main output in `06_Data_Analysis/02_output/` |
|----|----|----|
| 01 `01_prepare_records.R` | Dates, IPC section, number of inventors and applicants; lists records published before application | `records.parquet`, `check_pub_before_app.csv` |
| 02 `02_apply_date_corrections.R` | Applies the 23 manual date corrections in `01_raw_data/reviewed_inputs/23days_date_corrections.csv` (checked against the scans) | `records_corrected.parquet` |
| 03 `03_classify_applicants.R` | Applicant type (Kombinat, VEB, Academy, inventor as applicant, other, non-GDR), one row per unique patent (257,203), located inventors and applicants | `patents.parquet`, `inventor_bezirk.parquet` |
| 04 `04_build_raw_records.R` | Key variables of the original GESIS table, for the raw vs. cleaned comparison | `raw_records.parquet` |
| 05 `05_build_bezirk_data.R` | Bezirk-level data with fractional counts | `bezirk_year.parquet`, `bezirk_decade.parquet`, `bezirk_ipc_decade.parquet`, `bezirk_1989.gpkg` |

# Data cleaning (Python) – reproduction

## Original data

The original GESIS table is not stored in the Git repository. Download it and put it in `01_raw_data/` before running the steps; `01_raw_data/README.md` gives the exact file names and download links.

| File                                        |   Size | Place it in    | Needed by |
|---------------------------------------------|-------:|----------------|-----------|
| `DDR Patente_Regionaldaten GESIS_final.csv` | 244 MB | `01_raw_data/` | Python step 01 |

If a file is missing, the step that needs it stops and names the file.

## How to run

1.  Install Python 3.11 (<https://www.python.org/downloads/>). Nothing else needs to be installed: the one extra package (openpyxl 3.1.5) is included in the `.vendor` folder.

2.  Open the folder `03_Code_Cleaned` and double-click the six steps in order:

    | Step | File | What it does | Time |
    |----|----|----|----|
    | 01 | `01_filter_patents.py` | Keeps the 281,852 patents filed 1950-01-01 to 1990-10-02 | \< 1 min |
    | 02 | `02_audit_patent_identifiers.py` | Checks publication numbers and document links (audit only) | \< 1 min |
    | 03 | `03_rebuild_patent_master.py` | Extracts inventors, applicants/holders and their stated localities; writes `05_cleaned_data/all_patent_records.csv` | \~4 min |
    | 04 | `04_geocode_raw_entities.py` | Matches stated localities to 1989 municipalities | \~1 min |
    | 05 | `05_attach_historical_evidence.py` | Attaches the verified historical DDR locations and checks the report's coverage | \< 1 min |
    | 06 | `06_map_to_2025_geography.py` | Maps the locations to 2025 municipalities and Kreise | \~1 min |

    Each window shows its result and waits for Enter. If a step is started too early, it says which step to run first. A step can be run again at any time; it replaces only its own output.

At the end, step 06 prints the report's GDR coverage table.

## Folders

| Folder | Content |
|----|----|
| `01_raw_data` | GESIS patent table, Bezirk boundaries (`shape.zip`) and manual reviews (`reviewed_inputs/`: 5,713 reviewed patents, 23 date corrections) |
| `02_reference_data` | Gazetteers, crosswalks and the historical location evidence; sources in its README |
| `03_Code_Cleaned` | Python steps 01–06 and `pipeline_helpers.py` (file locations and the name/place extraction rules) |
| `04_intermediate_data` | Created by Python steps 01–05, one subfolder per step |
| `05_cleaned_data` | All patent records (step 03) and the four location tables (step 06); see its README |
| `06_Data_Analysis` | `01_data_preparation/`: R scripts that build the analysis data; `02_output/`: the analysis data sets they create |
| `07_Milestones` | Quarto milestone documents and their rendered HTML |
| `08_reports` | Research proposal, reports, presentation and Chinese companion documents |
| `renv/`, `renv.lock` | R package versions |

## Results (`05_cleaned_data`)

| File | One row per | Target level |
|----|----|----|
| `all_patent_records.csv` | patent record (281,852) | names and stated places of inventors and applicants/holders |
| `inventor_fine_to_modern_2025-12-31.csv` | patent × inventor location | 2025 municipality, else Kreis, else Bundesland |
| `applicant_holder_fine_to_modern_2025-12-31.csv` | patent × applicant/holder location | 2025 municipality, else Kreis, else Bundesland |
| `inventor_county_to_modern_2025-12-31.csv` | patent × inventor Kreis | 2025 Kreis, else Bundesland |
| `applicant_holder_county_to_modern_2025-12-31.csv` | patent × applicant/holder Kreis | 2025 Kreis, else Bundesland |
