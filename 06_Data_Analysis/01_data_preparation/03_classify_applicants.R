# 03_classify_applicants.R
# Step 3: classify the applicants, mark located inventors and applicants,
# and merge the records into unique patents.
#
# Input : 06_Data_Analysis/02_output/records_corrected.parquet (step 2)
#         05_cleaned_data/all_patent_records.csv (names of inventors and applicants)
#         04_intermediate_data/04_historical_geography/entity_geography_evidence.csv (applicant places)
#         05_cleaned_data/inventor_county_to_modern_2025-12-31.csv
#         05_cleaned_data/applicant_holder_county_to_modern_2025-12-31.csv
# Output: 06_Data_Analysis/02_output/patents.parquet           one row per unique patent (257,203)
#         06_Data_Analysis/02_output/inventor_bezirk.parquet   one row per patent x inventor Bezirk

library(here)
library(dplyr)
library(tidyr)
library(stringr)
library(data.table) # only fread(), to read the large csv files quickly
library(arrow)

# ---- 1. Read the corrected records and the names ----
records <- read_parquet(here("06_Data_Analysis/02_output/records_corrected.parquet"))

names <- fread(here("05_cleaned_data/all_patent_records.csv"),
               select = c("veroeffentlichungsnummer", "inventor_names", "applicant_holder_names"),
               colClasses = "character", encoding = "UTF-8") |>
  as_tibble()

records <- left_join(records, names, by = "veroeffentlichungsnummer")

# ---- 2. Is an inventor also an applicant? ----
# split the name lists ("；" between names) into one row per name and compare simplified names
simple_name <- function(x) str_to_lower(str_remove_all(x, "[^[:alpha:]]"))

inventor_names <- records |>
  select(veroeffentlichungsnummer, name = inventor_names) |>
  separate_longer_delim(name, "；") |>
  mutate(key = simple_name(name)) |>
  filter(key != "")

applicant_names <- records |>
  select(veroeffentlichungsnummer, name = applicant_holder_names) |>
  separate_longer_delim(name, "；") |>
  mutate(key = simple_name(name)) |>
  filter(key != "")

inventor_is_applicant <- inner_join(inventor_names, applicant_names,
                                    by = c("veroeffentlichungsnummer", "key"),
                                    relationship = "many-to-many") |>
  distinct(veroeffentlichungsnummer) |>
  pull()

# ---- 3. Are all located applicants outside the GDR? ----
foreign_pattern <- paste0("\\((USA|US|Italien|France|Frankreich|Schweiz|Österreich|",
                          "Großbritannien|England|Japan|Niederlande|Belgien|Polen|Ungarn|",
                          "Schweden|Dänemark|Finnland|Norwegen|UdSSR|CSSR|Kanada|",
                          "FR|CH|GB|AT|IT|NL|BE|PL|JP|SU|CS|BRD|WD)\\)")

applicant_places <- fread(here("04_intermediate_data/04_historical_geography/entity_geography_evidence.csv"),
                          select = c("veroeffentlichungsnummer", "role", "raw_city",
                                     "matched_country"),
                          colClasses = "character", encoding = "UTF-8") |>
  as_tibble() |>
  filter(role == "Applicant_or_Holder") |>
  mutate(outside_gdr = matched_country %in% c("BRD", "WEST_BERLIN") |
           str_detect(raw_city, regex(foreign_pattern, ignore_case = TRUE)),
         in_gdr = matched_country == "DDR")

non_gdr_applicant <- applicant_places |>
  group_by(veroeffentlichungsnummer) |>
  summarize(only_outside = any(outside_gdr) & !any(in_gdr)) |>
  filter(only_outside) |>
  pull(veroeffentlichungsnummer)

# ---- 4. Applicant type (6 categories, checked in this order) ----
# "Kombinat" is written in several ways in the applicant field:
#   in full or inside a word: "VEB Kombinat Polygraph", "VEB Chemiekombinat Bitterfeld"
#   with OCR errors:          "Bandstahlkornbinat" (m read as rn)
#   abbreviated:              "FUNKWERK ERFURT VEB K", "KOMB SEEVERKEHR", "Komb."
kombinat_pattern <- regex("k[o0][mr]n?b[i1l]nat|\\bKOMB\\b|\\bKomb\\.|\\bVEB K\\b",
                          ignore_case = TRUE)
academy_pattern  <- regex("Akademie|Hochschule|Universit|Institut|Forschung",
                          ignore_case = TRUE)

records <- records |>
  mutate(applicant_type = case_when(
    # organisations are checked before persons, because economic patents
    # often list the inventors next to the organisation
    veroeffentlichungsnummer %in% non_gdr_applicant     ~ "Non-GDR applicant",
    str_detect(applicant_holder_names, kombinat_pattern) ~ "Kombinat",
    str_detect(applicant_holder_names, "\\bVEB\\b")     ~ "VEB",
    str_detect(applicant_holder_names, academy_pattern) ~ "Academy/university/institute",
    veroeffentlichungsnummer %in% inventor_is_applicant ~ "Inventor as applicant",
    TRUE                                                 ~ "Other GDR organisation"
  ))

# ---- 5. One row per unique patent ----
patents <- records |>
  arrange(pub_date) |>
  group_by(patent) |>
  summarize(
    app_year     = as.integer(format(min(app_date, na.rm = TRUE), "%Y")),
    pub_year     = as.integer(format(first(pub_date, na_rm = TRUE), "%Y")),
    ipc_section  = first(ipc_section, na_rm = TRUE),
    n_inventors  = max(n_inventors),
    n_applicants = max(n_applicants),
    # a patent is a Kombinat patent if any of its documents names a Kombinat
    applicant_type = if_else(any(applicant_type == "Kombinat") &
                               first(applicant_type) != "Non-GDR applicant",
                             "Kombinat", first(applicant_type))
  ) |>
  mutate(lag = pub_year - app_year)

# ---- 6. Located in a GDR Bezirk? ----
read_bezirk <- function(file) {
  fread(here("05_cleaned_data", file),
        select = c("veroeffentlichungsnummer", "DDR_Bezirk_1989"),
        colClasses = "character", encoding = "UTF-8") |>
    as_tibble() |>
    filter(DDR_Bezirk_1989 != "") |>
    mutate(patent = str_remove(veroeffentlichungsnummer, "[A-Z][0-9]?$")) |>
    distinct(patent, bezirk = DDR_Bezirk_1989)
}
inventor_bezirk  <- read_bezirk("inventor_county_to_modern_2025-12-31.csv")
applicant_bezirk <- read_bezirk("applicant_holder_county_to_modern_2025-12-31.csv")

patents <- patents |>
  mutate(inv_located = as.integer(patent %in% inventor_bezirk$patent),
         app_located = as.integer(patent %in% applicant_bezirk$patent),
         decade = case_when(app_year <= 1959 ~ "1950s",
                            app_year <= 1969 ~ "1960s",
                            app_year <= 1979 ~ "1970s",
                            TRUE             ~ "1980s"))

# ---- 7. Save ----
write_parquet(patents, here("06_Data_Analysis/02_output/patents.parquet"))
write_parquet(inventor_bezirk, here("06_Data_Analysis/02_output/inventor_bezirk.parquet"))

cat("Unique patents:", nrow(patents), "\n")
cat("Analysis sample (inventor located):", sum(patents$inv_located), "\n")
print(count(filter(patents, inv_located == 1), decade, applicant_type) |>
        pivot_wider(names_from = decade, values_from = n))
