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

## Historical location evidence

`historical_ddr_location_evidence.csv` holds the location decisions behind the report's coverage
figures. Each row gives a patent number, a role (inventor or applicant/holder), the historical
DDR municipality, Kreis and Bezirk, the level that was confirmed (Gemeinde, Kreis or Bezirk),
the source of the decision and the original text it rests on. Text is kept in its original language.

| Source of the decision (`location_source`) | Rows | How it was made |
|---|---:|---|
| Frozen municipality | 267,968 | Municipality relations frozen on 1 Dec 2026 after visual review of candidate exports |
| Frozen county | 258,618 | Kreis relations frozen at the same time, where no municipality could be confirmed |
| Approved same-name backoff | 29,534 | Official 1989 review of same-name candidates, including the multi-city backoff |
| Unlimited unique same-name inference | 18,523 | A person's unique location taken from the same name in other patents, without a year limit |
| VEB dictionary candidate | 7,566 | Locations of state-owned enterprises (VEB) from the VEB register |
| Manual correction | 21 | Manual review of the patent cover page |

These decisions were made in earlier project stages and are supplied here as reference data;
steps 01–06 attach them to the patents but do not recreate them from the raw GESIS records.
Using this file, step 05 reproduces the report's historical DDR coverage exactly.
