#! python3.11
"""Step 05 - Attach the verified historical DDR locations to every patent.

Reads   04_intermediate_data/04_historical_geography/DDR_1989_Geography_raw_first.csv
          (publication list and GESIS columns from step 04)
        02_reference_data/historical_ddr_location_evidence.csv
          (582,230 verified historical location decisions: frozen municipality and Kreis
           relations, manual corrections, VEB dictionary links and same-name backoff)
Writes  04_intermediate_data/05_report_inputs/
          DDR_1989_Geography_report_replay.csv            historical locations, one slot per location
          DDR_Modern_Germany_Crosswalk_report_replay.csv  the same slots with official modern codes

Before writing, the step checks the historical DDR municipality coverage of the report:
163,269 patents for either role, 126,403 for inventors and 140,352 for applicants or holders.
"""
import csv
from collections import defaultdict

import pipeline_helpers as h

HIST_FIELDS = (
    "role", "DDR_Gemeinde", "DDR_admin_level_selected", "DDR_admin_code_selected",
    "DDR_Kreis_1989", "DDR_Bezirk_1989", "DDR_TGS_1989", "location_source", "location_evidence",
)
MOD_FIELDS = (
    "role", "DDR_Gemeinde_1989", "modern_Gemeinde", "modern_AGS", "modern_Kreis_AGS",
    "modern_crosswalk_status", "modern_crosswalk_source",
)
REPORT_MUNICIPALITY_COVERAGE = {"Inventor": 126403, "Applicant_or_Holder": 140352, "either role": 163269}
EXPECTED_PATENTS = 281852


def main():
    spine = h.require(h.HISTORICAL_GEOGRAPHY, "04_geocode_raw_entities.py")
    evidence = h.require(h.HISTORICAL_LOCATION_EVIDENCE)
    out = h.fresh_folder(h.STEP05_DIR)

    locations = defaultdict(list)
    with evidence.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            locations[record["publication_number"]].append(record)

    coverage = defaultdict(set)
    for pid, group in locations.items():
        for record in group:
            if record["DDR_admin_level_selected"] == "Gemeinde":
                coverage[record["role"]].add(pid)
    found = {"Inventor": len(coverage["Inventor"]), "Applicant_or_Holder": len(coverage["Applicant_or_Holder"]),
             "either role": len(set().union(*coverage.values()))}
    print("Historical DDR municipality coverage (patents):")
    for label, expected in REPORT_MUNICIPALITY_COVERAGE.items():
        print(f"  {label:<20} {found[label]:>9,}   report: {expected:,}")
    if found != REPORT_MUNICIPALITY_COVERAGE:
        raise h.StepError("The historical evidence does not reproduce the report's municipality coverage.")

    slots = max(map(len, locations.values()))
    seen = set()
    with spine.open(encoding="utf-8-sig", newline="") as source, \
         h.REPORT_HISTORICAL_INPUT.open("w", encoding="utf-8-sig", newline="") as hfile, \
         h.REPORT_MODERN_INPUT.open("w", encoding="utf-8-sig", newline="") as mfile:
        reader = csv.DictReader(source)
        base_fields = reader.fieldnames[:24]
        if len(base_fields) != 24 or base_fields[0] != "veroeffentlichungsnummer":
            raise h.StepError("Unexpected columns in the step 04 table; run 04_geocode_raw_entities.py again.")
        historical_writer, modern_writer = csv.writer(hfile), csv.writer(mfile)
        for writer, fields in ((historical_writer, HIST_FIELDS), (modern_writer, MOD_FIELDS)):
            writer.writerow(base_fields + [f"geo_{slot}_{field}" for slot in range(1, slots + 1) for field in fields])
        for row in reader:
            pid = row["veroeffentlichungsnummer"].strip()
            if not pid or pid in seen:
                raise h.StepError(f"Missing or duplicate publication number: {pid}")
            seen.add(pid)
            group = locations.get(pid, ())
            historical = [record[k] for record in group for k in HIST_FIELDS]
            modern_values = []
            for record in group:
                modern_values.extend((record["role"], record["DDR_Gemeinde"], *(record[k] for k in MOD_FIELDS[2:])))
            base = [row[k] for k in base_fields]
            historical_writer.writerow(base + historical + [""] * (slots * len(HIST_FIELDS) - len(historical)))
            modern_writer.writerow(base + modern_values + [""] * (slots * len(MOD_FIELDS) - len(modern_values)))
    if len(seen) != EXPECTED_PATENTS or not locations.keys() <= seen:
        raise h.StepError("The step 04 publication list differs from the report's 281,852 patents.")
    print(f"Wrote {len(seen):,} patents with up to {slots} locations each to {out.relative_to(h.ROOT)}")


if __name__ == "__main__":
    h.run_step("Step 05 - historical locations", main)
