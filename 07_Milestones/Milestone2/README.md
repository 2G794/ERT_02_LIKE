# Milestones

Quarto documents of the Empirical Research Task "Where and when did the GDR invent?".

| File | Content |
|------------------------------------|------------------------------------|
| `Milestone-2.qmd` | Milestone 2: the data set (source, Table one, descriptive statistics) |
| `Milestone-2.html` | Rendered version of `Milestone-2.qmd` (this is what is submitted) |
| `references.bib` | References cited in the documents |

## Input data (created by the scripts in `06_Data_Analysis/01_data_preparation/`)

| File | One row per |
|------------------------------------|------------------------------------|
| `06_Data_Analysis/02_output/patents.parquet` | unique patent (257,203) |
| `06_Data_Analysis/02_output/bezirk_decade.parquet` | Bezirk x decade (15 x 4) |
| `06_Data_Analysis/02_output/bezirk_ipc_decade.parquet` | Bezirk x IPC section x decade (15 x 8 x 4) |
| `06_Data_Analysis/02_output/bezirk_year.parquet` | Bezirk x year (15 x 41) |
| `06_Data_Analysis/02_output/bezirk_1989.gpkg` | Bezirk boundaries of 31.12.1989 (BKG) |

## Structure of `Milestone-2.qmd`

| Section | Code chunks | Content |
|------------------------|------------------------|------------------------|
| Setup | `setup` | loads packages and `patents.parquet` |
| 1 Source | – | data sources, sample period, from records to unique patents, reliability, variables, geographical coverage |
| 2 Table one | `table-one-data`, `table-one-a` to `table-one-d` | summary statistics by decade: A Bezirk level, B RTA, C patent level, D IPC sections |
| 3 Descriptive statistics | `plot-setup`, `fig-…` | 2 scatter plots, 2 histograms, 2 maps, patents by IPC section, located addresses over time |

The analysis sample are the 113,920 unique patents with at least one inventor located in a GDR Bezirk. Every figure states its coverage.
