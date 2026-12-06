# 02_apply_date_corrections.R
# Step 2: apply the manual date corrections.
# The 23 records listed by step 1 (06_Data_Analysis/02_output/check_pub_before_app.csv) were checked by hand
# against the scans: (22) = application date, (45) = publication date. The correct dates are
# stored in 01_raw_data/reviewed_inputs/23days_date_corrections.csv; the cleaned data are not changed.
#
# Input : 06_Data_Analysis/02_output/records.parquet (step 1)
#         01_raw_data/reviewed_inputs/23days_date_corrections.csv (manual check)
# Output: 06_Data_Analysis/02_output/records_corrected.parquet

library(here)
library(dplyr)
library(arrow)

# ---- 1. Read the records and the manual corrections ----
records <- read_parquet(here("06_Data_Analysis/02_output/records.parquet"))

corrections <- read.csv(here("01_raw_data/reviewed_inputs/23days_date_corrections.csv"),
                        colClasses = "character", na.strings = character(0),
                        fileEncoding = "UTF-8-BOM") |>
  select(veroeffentlichungsnummer, anmeldedatum_corrected,
         veroeffentlichungsdatum_corrected, note)

cat("Manual corrections:", nrow(corrections), "\n")

# ---- 2. Replace the dates ----
# an empty cell means "keep the original date"; "NA" means "no date on the scan"
records_corrected <- records |>
  left_join(corrections, by = "veroeffentlichungsnummer") |>
  mutate(
    anmeldedatum = if_else(!is.na(anmeldedatum_corrected) & anmeldedatum_corrected != "",
                           anmeldedatum_corrected, anmeldedatum),
    veroeffentlichungsdatum = if_else(!is.na(veroeffentlichungsdatum_corrected) &
                                        veroeffentlichungsdatum_corrected != "",
                                      veroeffentlichungsdatum_corrected, veroeffentlichungsdatum),
    veroeffentlichungsdatum = na_if(veroeffentlichungsdatum, "NA"),
    app_date = as.Date(anmeldedatum, format = "%d.%m.%Y"),
    pub_date = as.Date(veroeffentlichungsdatum, format = "%d.%m.%Y"),
    corrected = !is.na(anmeldedatum_corrected)
  ) |>
  select(-anmeldedatum_corrected, -veroeffentlichungsdatum_corrected, -note)

# ---- 3. Check: no record is published before its application any more ----
remaining <- sum(records_corrected$pub_date < records_corrected$app_date, na.rm = TRUE)
cat("Corrected records:", sum(records_corrected$corrected),
    "| still published before application:", remaining, "\n")
stopifnot(remaining == 0)

# ---- 4. Save ----
write_parquet(records_corrected, here("06_Data_Analysis/02_output/records_corrected.parquet"))
