# Reference data inventory

This directory contains the reference files identified in the project inventory. The original source files remain at their prior paths so existing scripts and audit trails continue to work. Files here are organized copies, with the original filenames and provenance listed below.

| Organized file | Original source | Status / use |
|---|---|---|
| `ddr_municipalities_1989.csv` | `address analysis/ddr/VG_Hist_Gemeinden_1989_1990.csv` | Historical DDR municipality gazetteer |
| `brd_municipalities_1989.csv` | `BRD_1989_Gazetteer/output/BRD_1989_市镇行政区划表.csv` | Historical BRD municipality table |
| `municipality_history.xlsx` | `address analysis/ddr/Deutschland_Gemeinden_1989_mit_Historie_Eine_Tabelle.xlsx` | Municipality history and cross-period references |
| `DDR_Gemeinden_1989_nach_Bezirk.xlsx` | `address analysis/ddr/DDR_Gemeinden_1989_nach_Bezirk.xlsx` | DDR municipality-to-Bezirk reference |
| `ddr_kreis_bezirk.xlsx` | `address analysis/ddr/DDR_1989_Bezirk_Kreis_Gemeinde.xlsx` | DDR Bezirk, Kreis, and Gemeinde relationships |
| `tgs_ags_crosswalk.xlsx` | `address analysis/ddr/Deutschland_Kreise_1989_AGS_TGS.xlsx` | Historical Kreis codes and TGS/AGS reference |
| `TBL_TGS_AGS.xlsx` | `address analysis/ddr/TBL_TGS_AGS.xlsx` | TGS/AGS coding reference |
| `historical_modern_crosswalk.csv` | `frozen_20261201/03_历史TGS_AGS至现代AGS_部分已核验.csv` | Partially verified historical-to-modern municipality crosswalk |
| `GV100_2025-12-31.xlsx` | Destatis, annual GV-ISys directory for 31 December 2025 | Current municipality names and AGS codes; used as the target geography for the four new matching tables. Source: https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/Archiv/GVAuszugJ/31122025_Auszug_GV.html |
| `veb_location_dictionary.csv` | `frozen_20261201/02_VEB企业去重字库.csv` | Deduplicated VEB entity and location reference |
| `country_code_mapping.csv` | `address analysis/ddr/1950-1990_历史国家与主要城市字库.csv` | Historical country and major-city reference |
| `ocr_correction_dictionary.csv` | `address analysis/ddr/OCR修复映射字库.csv` | OCR correction mappings |
| `manual_location_mapping.csv` | `analysis_20261203_frozen/09_地址复核/汇总交付/已核准地址修订.csv` | Reusable approved location corrections |
| `berlin_location_mapping.csv` | `address analysis/ddr/Berlin默认东德_明确西柏林关系.csv` | Berlin and West Berlin identification rules |
| `municipality_place_name_lexicon.csv` | `address analysis/市镇和村镇地名字库.csv` | Municipality and locality name lexicon |

No separate standalone Kombinat dictionary or German-name protection dictionary was found in the project files. They have not been fabricated; Kombinat entries may be present in the VEB dictionary, while a German-name dictionary remains to be assembled if needed.
