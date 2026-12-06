# 01_raw_data

Original input files. Large files are not stored in the Git repository; download them and save them here **under exactly the names below**, otherwise the scripts stop and name the missing file.

| Save as | Source | Needed by |
|----|----|----|
| `DDR Patente_Regionaldaten GESIS_final.csv` | Comprehensive Patent Database of the GDR (Hipp et al. 2024), GESIS: <https://doi.org/10.7802/2448> | Python step 01 |
| `shape.zip` | Administrative boundaries of the GDR on 31.12.1989 (BKG VG-Hist), download: <https://datashare.tu-dresden.de/s/MexAsHg6NBRc9YP> | R step 04 (`04_build_bezirk_data.R`) |

`shape.zip` is used as downloaded; the script unzips it and uses the Bezirk layer (`STG == "DDR"`).

## In the repository

| File | Content |
|----|----|
| `reviewed_inputs/OCR_5713.xlsx` | Manual review of 5,713 patents against the scans (Python step 03) |
| `reviewed_inputs/23days_date_corrections.csv` | 23 records whose publication date preceded the application date, corrected against the scans (R step 02) |
