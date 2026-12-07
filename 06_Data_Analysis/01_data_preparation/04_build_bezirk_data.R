# 04_build_bezirk_data.R
# Builds the Bezirk-level data from the patent-level data..
#
# Input : 06_Data_Analysis/02_output/patents.parquet, 06_Data_Analysis/02_output/inventor_bezirk.parquet (03_classify_applicants.R)
#         01_raw_data/shape.zip (BKG VG-Hist, boundaries of 31.12.1989)
# Output: 06_Data_Analysis/02_output/bezirk_decade.parquet      one row per Bezirk x decade
#         06_Data_Analysis/02_output/bezirk_ipc_decade.parquet  one row per Bezirk x IPC section x decade
#         06_Data_Analysis/02_output/bezirk_year.parquet        one row per Bezirk x year
#         06_Data_Analysis/02_output/bezirk_1989.gpkg           Bezirk boundaries
#         06_Data_Analysis/02_output/gemeinde_decade.parquet    one row per municipality x decade
#         06_Data_Analysis/02_output/gemeinde_1989.gpkg         municipality locations (points)
#         06_Data_Analysis/02_output/organisations.parquet      unique patents per applicant name

library(here)
library(dplyr)
library(tidyr)
library(arrow)
library(sf)
library(stringr)
library(data.table) # only fread(), to read the large csv files quickly

# 1. Read the patent-level data ------------------------------------------------
patents         <- read_parquet(here("06_Data_Analysis/02_output/patents.parquet"))
inventor_bezirk <- read_parquet(here("06_Data_Analysis/02_output/inventor_bezirk.parquet"))

# 2. Fractional counting --------------------------------------------------------
# a patent with inventors in two Bezirke counts 1/2 in each
patent_bezirk <- inventor_bezirk |>
  group_by(patent) |>
  mutate(weight = 1 / n()) |>
  ungroup() |>
  left_join(select(patents, patent, app_year, decade, ipc_section), by = "patent")

# 3. Bezirk x year: number of patents ----------------------------------------------
bezirk_year <- patent_bezirk |>
  group_by(bezirk, app_year) |>
  summarize(patents = sum(weight), .groups = "drop") |>
  complete(bezirk, app_year = 1950:1990, fill = list(patents = 0))

# 4. Bezirk x decade: patents, share, previous share, next decade's patents --------
bezirk_decade <- patent_bezirk |>
  group_by(bezirk, decade) |>
  summarize(patents = sum(weight), .groups = "drop") |>
  complete(bezirk, decade, fill = list(patents = 0)) |>
  group_by(decade) |>
  mutate(share = 100 * patents / sum(patents)) |>   # in %
  group_by(bezirk) |>
  arrange(decade, .by_group = TRUE) |>
  mutate(share_prev   = lag(share),                 # NA in the 1950s
         patents_next = lead(patents)) |>           # NA in the 1980s
  ungroup()

# 5. Bezirk x IPC section x decade: RTA ----------------------------------------------
# RTA = share of a section in the Bezirk / share of the section in the GDR
bezirk_ipc_decade <- patent_bezirk |>
  filter(!is.na(ipc_section)) |>
  group_by(bezirk, ipc_section, decade) |>
  summarize(patents = sum(weight), .groups = "drop") |>
  complete(bezirk, ipc_section, decade, fill = list(patents = 0)) |>
  group_by(bezirk, decade) |>
  mutate(share_in_bezirk = patents / sum(patents)) |>
  group_by(ipc_section, decade) |>
  mutate(share_in_gdr = sum(patents)) |>
  group_by(decade) |>
  mutate(share_in_gdr = share_in_gdr / sum(patents),
         rta = share_in_bezirk / share_in_gdr) |>
  ungroup()

# number of specialised sections (RTA > 1) per Bezirk and decade
n_spec <- bezirk_ipc_decade |>
  group_by(bezirk, decade) |>
  summarize(n_spec = sum(rta > 1), .groups = "drop")

bezirk_decade <- left_join(bezirk_decade, n_spec, by = c("bezirk", "decade"))

# 6. Bezirk boundaries of 31.12.1989 -------------------------------------------------
shape_dir <- file.path(tempdir(), "vg_hist")
unzip(here("01_raw_data/shape.zip"), exdir = shape_dir)

bezirke <- st_read(file.path(shape_dir, "VG-Hist_1989-12-31_LAN.shp"), quiet = TRUE) |>
  filter(STG == "DDR") |>                # 14 Bezirke and East Berlin
  select(bezirk = GEN) |>
  st_simplify(dTolerance = 500)

# check: every Bezirk name of the patent data is on the map
stopifnot(all(bezirk_decade$bezirk %in% bezirke$bezirk))

# 7. Municipality x decade -----------------------------------------------------------
# inventor locations at the level of the municipality (1989 boundaries)
inventor_gemeinde <- fread(here("05_cleaned_data/inventor_fine_to_modern_2025-12-31.csv"),
                           select = c("veroeffentlichungsnummer", "DDR_admin_level_selected",
                                      "DDR_TGS_1989", "DDR_Gemeinde_1989"),
                           colClasses = "character", encoding = "UTF-8") |>
  as_tibble() |>
  filter(DDR_admin_level_selected == "Gemeinde") |>
  mutate(patent = str_remove(veroeffentlichungsnummer, "[A-Z][0-9]?$")) |>
  distinct(patent, tgs = DDR_TGS_1989, gemeinde = DDR_Gemeinde_1989) |>
  # fractional counting: a patent with inventors in two municipalities counts 1/2 in each
  group_by(patent) |>
  mutate(weight = 1 / n()) |>
  ungroup() |>
  inner_join(select(patents, patent, decade), by = "patent")

gemeinde_decade <- inventor_gemeinde |>
  group_by(tgs, gemeinde, decade) |>
  summarize(patents   = sum(weight),   # fractional count
            patents_n = n(),           # unique patents with an inventor in the municipality
            .groups = "drop")

# 8. Municipality locations of 31.12.1989 (points) -------------------------------------------
gemeinden <- st_read(file.path(shape_dir, "VG-Hist_1989-12-31_GEM.shp"), quiet = TRUE) |>
  filter(STG == "DDR") |>
  select(tgs = TGS, gemeinde = GEN) |>
  st_zm()   # the layer stores each municipality as a point

# check: every municipality of the patent data is on the map
stopifnot(all(gemeinde_decade$tgs %in% gemeinden$tgs))

# 9. Organisations: unique patents per applicant name ----------------------------------
# applicant names of all records; one name may appear in several documents of a patent
organisations <- fread(here("05_cleaned_data/all_patent_records.csv"),
                       select = c("veroeffentlichungsnummer", "applicant_holder_names"),
                       colClasses = "character", encoding = "UTF-8") |>
  as_tibble() |>
  mutate(patent = str_remove(veroeffentlichungsnummer, "[A-Z][0-9]?$")) |>
  separate_longer_delim(applicant_holder_names, "；") |>
  mutate(name = str_squish(str_to_upper(applicant_holder_names))) |>
  filter(name != "") |>
  # two spellings of the Academy of Sciences
  mutate(name = recode(name, "ADW DDR" = "AKAD WISSENSCHAFTEN DDR")) |>
  distinct(patent, name) |>
  inner_join(select(patents, patent, applicant_type), by = "patent") |>
  # GDR applicants only: no foreign applicant, and no foreign company name
  filter(applicant_type != "Non-GDR applicant",
         !str_detect(name, "\\b(AG|GMBH|INC|CORP|CORPORATION|LTD|LIMITED|SA|NV|BV|SPA|KK|AB|OY|CO|SARL|SRL)\\b")) |>
  count(name, name = "patents") |>
  arrange(desc(patents))

# 10. Save -------------------------------------------------------------------------------
write_parquet(bezirk_year,       here("06_Data_Analysis/02_output/bezirk_year.parquet"))
write_parquet(bezirk_decade,     here("06_Data_Analysis/02_output/bezirk_decade.parquet"))
write_parquet(bezirk_ipc_decade, here("06_Data_Analysis/02_output/bezirk_ipc_decade.parquet"))
st_write(bezirke, here("06_Data_Analysis/02_output/bezirk_1989.gpkg"), delete_dsn = TRUE, quiet = TRUE)
write_parquet(gemeinde_decade, here("06_Data_Analysis/02_output/gemeinde_decade.parquet"))
st_write(gemeinden, here("06_Data_Analysis/02_output/gemeinde_1989.gpkg"), delete_dsn = TRUE, quiet = TRUE)
write_parquet(organisations,   here("06_Data_Analysis/02_output/organisations.parquet"))

cat("Bezirke:", n_distinct(bezirk_decade$bezirk), "\n")
print(bezirk_decade |> group_by(decade) |> summarize(total = sum(patents)))
