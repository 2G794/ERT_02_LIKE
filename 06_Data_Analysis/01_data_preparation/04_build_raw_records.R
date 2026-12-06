# 04_build_raw_records.R
# Key variables of the ORIGINAL GESIS table (before cleaning), one row per record,
# so that Table 1 can compare the raw and the cleaned data.
# Input : the original GESIS rows as split (unchanged) by Python step 01:
#         04_intermediate_data/01_time_split/*.csv
# Output: 06_Data_Analysis/02_output/raw_records.parquet

library(here)
library(data.table)
library(arrow)

files <- c("patents_1950-01-01_to_1990-10-02.csv", "patents_outside_application_date_range.csv",
           "patents_missing_or_invalid_application_date.csv")
raw <- rbindlist(lapply(files, function(f)
  fread(here("04_intermediate_data/01_time_split", f),
        select = c("veroeffentlichungsnummer", "anmeldedatum", "veroeffentlichungsdatum",
                   "erfinder", "gemeinde_1"),
        colClasses = "character", encoding = "UTF-8")))
stopifnot(nrow(raw) == 286478)

as_date <- function(x) as.IDate(x, format = "%d.%m.%Y")
raw[, `:=`(app = as_date(anmeldedatum), pub = as_date(veroeffentlichungsdatum))]

raw_records <- raw[, .(
  app_year     = year(app),
  lag          = as.numeric(year(pub) - year(app)),
  n_inventors  = fifelse(is.na(erfinder) | trimws(erfinder) == "", 0L,
                         lengths(strsplit(erfinder, "[;；]"))),
  has_gemeinde = as.integer(!is.na(gemeinde_1) & gemeinde_1 != "")
)]

write_parquet(raw_records, here("06_Data_Analysis/02_output/raw_records.parquet"))
cat("Raw records:", nrow(raw_records), "\n")
