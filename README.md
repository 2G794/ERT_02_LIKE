# Where and when did the GDR invent?

Empirical Research Task, TU Dresden. Author: Like He. Supervisor: Marta Bernardi.

Data: Comprehensive Patent Database of the GDR (Hipp et al. 2024, GESIS, <https://doi.org/10.7802/2448>).

## How to run

1.  **Original data.** Put the GESIS table and `shape.zip` in `01_raw_data/` (file names and links in `01_raw_data/README.md`).
2.  **Python cleaning.** Install Python 3.11 and run `pip install openpyxl`. Then run the six scripts in `03_Code_Cleaned/` in order (01 → 06). Results go to `05_cleaned_data/`.
3.  **R data preparation.** Open `ERT_02_LIKE.Rproj` in RStudio and run the four scripts in `06_Data_Analysis/01_data_preparation/` in order (01 → 04). Results go to `06_Data_Analysis/02_output/`.
4.  **Milestones.** Render the `.qmd` files in `07_Milestones/`.

## Folders

| Folder | Content |
|----|----|
| `01_raw_data` | Original data and manual reviews |
| `02_reference_data` | Gazetteers and crosswalks (sources in its README) |
| `03_Code_Cleaned` | Python cleaning, steps 01–06 |
| `04_intermediate_data` | Created by Python steps 01–05 |
| `05_cleaned_data` | Cleaned data (created by Python) |
| `06_Data_Analysis` | R scripts and the analysis data they create |
| `07_Milestones` | Milestone documents |
| `08_reports` | Proposal and reports |
