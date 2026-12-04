# DDR patent geography – reproduction

This folder rebuilds, from the original GESIS patent table, the historical DDR coverage figures of
the report and four tables that assign every located inventor and applicant/holder to the German
municipalities and Kreise of 31 December 2025.

## Large input files

Two input files are too large for the Git repository and are supplied separately. Put them here
before running the steps:

| File | Size | Place it in |
|---|---:|---|
| `DDR Patente_Regionaldaten GESIS_final.csv` | 244 MB | `01_raw_data/` |
| `historical_ddr_location_evidence.csv` | 99 MB | `02_reference_data/` |

If a file is missing, the step that needs it stops and names the file.

## How to run

1. Install Python 3.11 (https://www.python.org/downloads/). Nothing else needs to be installed:
   the one extra package (openpyxl 3.1.5) is included in the `.vendor` folder.
2. Open the folder `03_scripts` and double-click the six steps in order:

   | Step | File | What it does | Time |
   |---|---|---|---|
   | 01 | `01_filter_patents.py` | Keeps the 281,852 patents filed 1950-01-01 to 1990-10-02 | < 1 min |
   | 02 | `02_audit_patent_identifiers.py` | Checks publication numbers and document links (audit only) | < 1 min |
   | 03 | `03_rebuild_patent_master.py` | Extracts inventors, applicants/holders and their stated localities | ~4 min |
   | 04 | `04_geocode_raw_entities.py` | Matches stated localities to 1989 municipalities | ~1 min |
   | 05 | `05_attach_historical_evidence.py` | Attaches the verified historical DDR locations and checks the report's coverage | < 1 min |
   | 06 | `06_map_to_2025_geography.py` | Maps the locations to 2025 municipalities and Kreise | ~1 min |

   Each window shows its result and waits for Enter. If a step is started too early, it says which
   step to run first. A step can be run again at any time; it replaces only its own output.

At the end, step 06 prints the report's GDR coverage table and confirms that the four tables are
identical to the reference run (`expected_sha256.json`).

## Folders

| Folder | Content |
|---|---|
| `01_raw_data` | GESIS patent table and the saved manual review of 5,713 patents (`reviewed_inputs/OCR_5713.xlsx`) |
| `02_reference_data` | Gazetteers, crosswalks and the historical location evidence; sources in its README |
| `03_scripts` | Steps 01–06 and `pipeline_helpers.py` (file locations and the name/place extraction rules) |
| `04_intermediate_data` | Created by steps 01–05, one subfolder per step |
| `05_cleaned_data` | Created by step 06: the four final tables and their manifest |
| `08_reports` | Research report and proposal |

## Results (`05_cleaned_data`)

| File | One row per | Target level |
|---|---|---|
| `inventor_fine_to_modern_2025-12-31.csv` | patent × inventor location | 2025 municipality, else Kreis, else Bundesland |
| `applicant_holder_fine_to_modern_2025-12-31.csv` | patent × applicant/holder location | 2025 municipality, else Kreis, else Bundesland |
| `inventor_county_to_modern_2025-12-31.csv` | patent × inventor Kreis | 2025 Kreis, else Bundesland |
| `applicant_holder_county_to_modern_2025-12-31.csv` | patent × applicant/holder Kreis | 2025 Kreis, else Bundesland |

The column `match_method` states how each row was matched (official crosswalk, exact name, Kreis of
the matched municipality, or Bundesland fallback). No fuzzy matching is used.

## Notes

- No OCR is run and nothing is downloaded. Step 03 uses saved manual review results only.
- The historical DDR locations come from `02_reference_data/historical_ddr_location_evidence.csv`,
  which records decisions made in earlier project stages (see `02_reference_data/README.md`).
- The report's coverage figures are counted on the 1989 geography before step 06. They are not the
  row counts of the final tables.
