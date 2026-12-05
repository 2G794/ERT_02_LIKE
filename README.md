# Where and when did the GDR invent?

Empirical Research Task (TU Dresden), supervisor: Marta Bernardi. Author: Like He.

The project describes where and when inventions were made in the GDR between 1950 and 1990, using the Comprehensive Patent Database of the GDR (Hipp et al. 2024, GESIS, <https://doi.org/10.7802/2448>, downloaded October 2026). It has two parts:

1.  **Data cleaning (Python, `03_scripts`)**: extracts inventors, applicants and their places from the patent texts and matches them to 1989 Bezirke and 2025 municipalities.
2.  **Analysis and reporting (R, this `.Rproj`)**: builds small analysis data sets and renders the milestone documents in `Milestones/`.

## Quick start: replicate the analysis

Open `ERT_02_LIKE.Rproj` in RStudio, then run in the console:

``` r
renv::restore()                                   # install the package versions in renv.lock
source(here::here("R/wrangle/01_build_analysis_data.R"))
quarto::quarto_render(here::here("Milestones/Milestone-2.qmd"))
```

`01_build_analysis_data.R` needs the outputs of the Python steps below (`04_intermediate_data`, `05_cleaned_data`). It writes to `output/`:

| File | One row per |
|------------------------------------|------------------------------------|
| `patents.parquet` | unique patent (257,203) |
| `patent_bezirk.parquet` | patent × inventor Bezirk, with fractional weight |
| `bezirk_year.parquet` | Bezirk × application year, with 1989 population |
| `bezirk_1989.gpkg` | Bezirk boundaries of 31.12.1989 (BKG VG-Hist, `01_raw_data/shape.zip`) |

Manual date corrections for 23 records whose publication date preceded the application date are stored in `01_raw_data/reviewed_inputs/date_corrections.csv` (checked against the scans) and applied in `01_build_analysis_data.R`. `R/checks/check_pub_before_app.R` lists such records.

# Data cleaning (Python) – reproduction

This folder rebuilds, from the original GESIS patent table, the historical DDR coverage figures of the report and four tables that assign every located inventor and applicant/holder to the German municipalities and Kreise of 31 December 2025.

## Large input files

The input file is too large for the Git repository and supplied separately. Put them here before running the steps:

| File                                        |   Size | Place it in    |
|---------------------------------------------|-------:|----------------|
| `DDR Patente_Regionaldaten GESIS_final.csv` | 244 MB | `01_raw_data/` |

If a file is missing, the step that needs it stops and names the file.

## How to run

1.  Install Python 3.11 (<https://www.python.org/downloads/>). Nothing else needs to be installed: the one extra package (openpyxl 3.1.5) is included in the `.vendor` folder.

2.  Open the folder `03_scripts` and double-click the six steps in order:

    | Step | File | What it does | Time |
    |------------------|------------------|------------------|------------------|
    | 01 | `01_filter_patents.py` | Keeps the 281,852 patents filed 1950-01-01 to 1990-10-02 | \< 1 min |
    | 02 | `02_audit_patent_identifiers.py` | Checks publication numbers and document links (audit only) | \< 1 min |
    | 03 | `03_rebuild_patent_master.py` | Extracts inventors, applicants/holders and their stated localities | \~4 min |
    | 04 | `04_geocode_raw_entities.py` | Matches stated localities to 1989 municipalities | \~1 min |
    | 05 | `05_attach_historical_evidence.py` | Attaches the verified historical DDR locations and checks the report's coverage | \< 1 min |
    | 06 | `06_map_to_2025_geography.py` | Maps the locations to 2025 municipalities and Kreise | \~1 min |

    Each window shows its result and waits for Enter. If a step is started too early, it says which step to run first. A step can be run again at any time; it replaces only its own output.

At the end, step 06 prints the report's GDR coverage table and confirms that the four tables are identical to the reference run (`expected_sha256.json`).

## Folders

| Folder | Content |
|------------------------------------|------------------------------------|
| `01_raw_data` | GESIS patent table and the saved manual review of 5,713 patents (`reviewed_inputs/OCR_5713.xlsx`) |
| `02_reference_data` | Gazetteers, crosswalks and the historical location evidence; sources in its README |
| `03_scripts` | Steps 01–06 and `pipeline_helpers.py` (file locations and the name/place extraction rules) |
| `04_intermediate_data` | Created by steps 01–05, one subfolder per step |
| `05_cleaned_data` | Created by step 06: the four final tables and their manifest |
| `08_reports` | Research reports and proposal |
| `R/` | R scripts: `wrangle/` builds the analysis data, `checks/` data checks |
| `output/` | Small analysis data sets created by R (committed) |
| `Milestones/` | Quarto milestone documents and their rendered HTML |
| `renv/`, `renv.lock` | R package versions |

## Results (`05_cleaned_data`)

| File | One row per | Target level |
|------------------------|------------------------|------------------------|
| `inventor_fine_to_modern_2025-12-31.csv` | patent × inventor location | 2025 municipality, else Kreis, else Bundesland |
| `applicant_holder_fine_to_modern_2025-12-31.csv` | patent × applicant/holder location | 2025 municipality, else Kreis, else Bundesland |
| `inventor_county_to_modern_2025-12-31.csv` | patent × inventor Kreis | 2025 Kreis, else Bundesland |
| `applicant_holder_county_to_modern_2025-12-31.csv` | patent × applicant/holder Kreis | 2025 Kreis, else Bundesland |

The column `match_method` states how each row was matched (official crosswalk, exact name, Kreis of the matched municipality, or Bundesland fallback). No fuzzy matching is used.
