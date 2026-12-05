# Reference data

All reference tables used by steps 01–06. None of them is changed by the pipeline.

| File | Content | Source | Used in step |
|---|---|---|---|
| `ddr_municipalities_1989.csv` | DDR municipalities in 1989 with Kreis, Bezirk, AGS and TGS codes | BKG, *Verwaltungsgebiete historisch* (VG-Hist), table `VG_Hist_Gemeinden_1989_1990`: https://gdz.bkg.bund.de/index.php/default/verwaltungsgebiete-historisch-vg-hist.html | 03, 04 |
| `brd_municipalities_1989.csv` | West German (BRD and West Berlin) municipalities and localities on 31 Dec 1989, with alternative names | Project export of a 1989 BRD gazetteer | 03, 04 |
| `municipality_place_name_lexicon.csv` | Place and locality names with historical aliases | Project lexicon of modern localities (GOV) with historical aliases; the historical affiliation of each entry is not independently verified | 03 |
| `country_code_mapping.csv` | Countries and major foreign cities 1950–1990 with German and historical names | Project register of historical countries and major cities | 03 |
| `historical_modern_crosswalk.csv` | 1989 DDR municipality code (TGS) → modern municipality and Kreis code (AGS) | Project crosswalk compiled from the official municipality directory (statistikportal.de, *Gemeindeverzeichnis*); partially verified | 04 |
| `historical_ddr_location_evidence.csv` | 582,230 verified historical location decisions (one row per patent, role and location) | See below | 05 |
| `GV100_2025-12-31.xlsx` | All German municipalities and Kreise on 31 Dec 2025 with AGS codes | Destatis, GV-ISys annual directory 31.12.2025: https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/Archiv/GVAuszugJ/31122025_Auszug_GV.html | 06 |

