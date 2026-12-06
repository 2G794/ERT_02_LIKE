# 04_build_bezirk_data.R
# Builds the Bezirk-level data from the patent-level data.
#
# Input : 06_Data_Analysis/02_output/patents.parquet, 06_Data_Analysis/02_output/inventor_bezirk.parquet (03_classify_applicants.R)
#         01_raw_data/shape.zip (BKG VG-Hist, boundaries of 31.12.1989)
# Output: 06_Data_Analysis/02_output/bezirk_decade.parquet      one row per Bezirk x decade
#         06_Data_Analysis/02_output/bezirk_ipc_decade.parquet  one row per Bezirk x IPC section x decade
#         06_Data_Analysis/02_output/bezirk_year.parquet        one row per Bezirk x year
#         06_Data_Analysis/02_output/bezirk_1989.gpkg           Bezirk boundaries

library(here)
library(dplyr)
library(tidyr)
library(arrow)
library(sf)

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

# 7. Save -------------------------------------------------------------------------------
write_parquet(bezirk_year,       here("06_Data_Analysis/02_output/bezirk_year.parquet"))
write_parquet(bezirk_decade,     here("06_Data_Analysis/02_output/bezirk_decade.parquet"))
write_parquet(bezirk_ipc_decade, here("06_Data_Analysis/02_output/bezirk_ipc_decade.parquet"))
st_write(bezirke, here("06_Data_Analysis/02_output/bezirk_1989.gpkg"), delete_dsn = TRUE, quiet = TRUE)

cat("Bezirke:", n_distinct(bezirk_decade$bezirk), "\n")
print(bezirk_decade |> group_by(decade) |> summarize(total = sum(patents)))
