# 01_prepare_records.R
# Step 1: prepare the cleaned patent records for the analysis (one row per publication record).
# While checking these records, we found 23 records whose publication date is earlier than
# their application date. They are written to a check file and corrected by hand (step 2).
#
# Input : 05_cleaned_data/all_patent_records.csv (Python step 03, all patent records)
# Output: 06_Data_Analysis/02_output/records.parquet                  one row per publication record (281,852)
#         06_Data_Analysis/02_output/check_pub_before_app.csv         records to check against the scans

library(here)
library(dplyr)
library(stringr)
library(data.table) # only fread(), to read the large csv file quickly
library(arrow)

# ---- 1. Read the patent master table ----
master <- fread(here("05_cleaned_data/all_patent_records.csv"),
                select = c("veroeffentlichungsnummer", "anmeldedatum",
                           "veroeffentlichungsdatum", "ipchauptklasse", "titel", "pdfurl",
                           "inventor_names", "applicant_holder_names"),
                colClasses = "character", encoding = "UTF-8") |>
  as_tibble()

# ---- 2. Create the record-level variables ----
records <- master |>
  mutate(
    # patent id: publication number without the kind code (A1, B1, ...)
    patent      = str_remove(veroeffentlichungsnummer, "[A-Z][0-9]?$"),
    app_date    = as.Date(anmeldedatum, format = "%d.%m.%Y"),
    pub_date    = as.Date(veroeffentlichungsdatum, format = "%d.%m.%Y"),
    ipc_section = str_sub(str_trim(ipchauptklasse), 1, 1),
    ipc_section = if_else(ipc_section %in% LETTERS[1:8], ipc_section, NA), # only A-H
    # names are separated by the full-width semicolon "；"
    n_inventors  = if_else(inventor_names == "", 0L,
                           str_count(inventor_names, "；") + 1L),
    n_applicants = if_else(applicant_holder_names == "", 0L,
                           str_count(applicant_holder_names, "；") + 1L)
  )

# ---- 3. Check: publication date before application date ----
to_check <- records |>
  filter(!is.na(app_date), !is.na(pub_date), pub_date < app_date) |>
  arrange(veroeffentlichungsnummer) |>
  mutate(nr = row_number(), days = as.integer(pub_date - app_date)) |>
  select(nr, veroeffentlichungsnummer, anmeldedatum, veroeffentlichungsdatum, days, titel, pdfurl)

dir.create(here("06_Data_Analysis/02_output"), showWarnings = FALSE)
write.csv(to_check, here("06_Data_Analysis/02_output/check_pub_before_app.csv"), row.names = FALSE,
          fileEncoding = "UTF-8")
cat("Records published before application:", nrow(to_check),
    "-> written to 06_Data_Analysis/02_output/check_pub_before_app.csv\n")

# ---- 4. Save ----
records |>
  select(veroeffentlichungsnummer, patent, anmeldedatum, veroeffentlichungsdatum,
         app_date, pub_date, ipc_section, n_inventors, n_applicants) |>
  write_parquet(here("06_Data_Analysis/02_output/records.parquet"))

cat("Records:", nrow(records), "\n")
