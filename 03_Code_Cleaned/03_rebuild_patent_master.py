#! python3.11
"""Step 03 - Extract inventors, applicants/holders and their localities.

Reads   04_intermediate_data/01_time_split/patents_1950-01-01_to_1990-10-02.csv
        01_raw_data/reviewed_inputs/OCR_5713.xlsx  (saved manual review of 5,713 patents; no OCR is run)
        02_reference_data: 1989 DDR/BRD municipalities, place-name lexicon, country/city table
Writes  05_cleaned_data/
          all_patent_records.csv       all 281,852 patent records: all GESIS columns + inventor_names,
                                       inventor_localities, applicant_holder_names,
                                       applicant_holder_localities
        04_intermediate_data/03_patent_master/
          entity_address_evidence.csv  one row per person/organisation with the text it came from
          review_summary.csv           counts

For the 5,713 manually reviewed patents the three saved readings (GESIS table, text PDF, OCR
transcription) in the review workbook are used; for all other patents the GESIS fields are used.
The extraction rules are in pipeline_helpers.py, section 4.
"""
import csv
import json
import sys
from collections import Counter, defaultdict

import pipeline_helpers as h

import openpyxl  # from the project's .vendor folder (added to the path by pipeline_helpers)

DERIVED = ("inventor_names", "inventor_localities", "applicant_holder_names", "applicant_holder_localities")
REVIEW_SHEET = "Patent address review"
EXPECTED_PATENTS = 281852
EXPECTED_REVIEWED = 5713


def cell(value):
    return str(value).strip() if value is not None else ""


def read_manual_review():
    """{publication number: [(source, role, source text), ...]} from the saved review workbook."""
    book = openpyxl.load_workbook(h.require(h.MANUAL_REVIEW_WORKBOOK), read_only=True)
    try:
        if REVIEW_SHEET not in book.sheetnames:
            raise h.StepError(f"The review workbook has no sheet named '{REVIEW_SHEET}'.")
        rows = book[REVIEW_SHEET].values
        header = next(rows)
        records = defaultdict(list)
        for values in rows:
            row = dict(zip(header, values))
            records[row["publication_number"]].append(tuple(cell(row[k]) for k in ("source", "role", "source_text")))
    finally:
        book.close()
    if len(records) != EXPECTED_REVIEWED or any(len(items) != 6 for items in records.values()):
        raise h.StepError("The review workbook does not hold 5,713 patents with 6 source rows each.")
    return records


def main():
    source = h.require(h.FILTERED_PATENTS, "01_filter_patents.py")
    out = h.fresh_folder(h.STEP03_DIR)
    master_path = h.PATENT_MASTER
    master_path.parent.mkdir(exist_ok=True)
    evidence_path = out / "entity_address_evidence.csv"

    h.use_known_places(h.load_known_places())
    reviewed = read_manual_review()

    counts = Counter()
    patents, inventors, applicants = set(), set(), set()
    with source.open(encoding="utf-8-sig", newline="") as inp, \
         master_path.open("w", encoding="utf-8-sig", newline="") as master, \
         evidence_path.open("w", encoding="utf-8-sig", newline="") as ev:
        reader = csv.DictReader(inp, delimiter=";")
        fields = list(reader.fieldnames)
        writer = csv.writer(master, delimiter=";")
        writer.writerow(fields + list(DERIVED))
        evidence_writer = csv.writer(ev, delimiter=";")
        evidence_writer.writerow(("publication_number", "role", "name", "location", "status", "source_evidence"))
        for n, raw in enumerate(reader, 1):
            pid = (raw.get("veroeffentlichungsnummer") or "").strip()
            if not pid or pid in patents:
                raise h.StepError(f"Missing or duplicate publication number at input row {n}: {pid}")
            patents.add(pid)
            if pid in reviewed:
                inputs = reviewed[pid]
                counts["saved_manual_review_patents"] += 1
            else:
                inputs = [("Original GESIS table", h.ROLES[0], raw.get("erfinder", "") or ""),
                          ("Original GESIS table", h.ROLES[1], raw.get("anmelderinhaber", "") or "")]
                counts["raw_only_patents"] += 1
            derived, audit = h.entity_fields(pid, inputs)
            writer.writerow([raw.get(c, "") or "" for c in fields] + derived)
            for proof_pid, role, name, location, status, text in audit:
                english_role = ("inventor", "applicant_holder")[h.ROLES.index(role)]
                evidence_writer.writerow((proof_pid, english_role, name, location, status, text))
                counts["entity_evidence_rows"] += 1
            for role, names, cities, bucket in (("inventor", derived[0], derived[1], inventors),
                                                ("applicant_holder", derived[2], derived[3], applicants)):
                name_parts = [x.strip() for x in names.split("；") if x.strip()]
                city_parts = [x.strip() for x in cities.split("；")]
                for i, name in enumerate(name_parts):
                    bucket.add((role, h.person_identity(name)))
                    city = city_parts[i] if i < len(city_parts) else h.MISSING
                    if city and city != h.MISSING:
                        counts[role + "_entries_with_direct_city"] += 1
            if n % 50000 == 0:
                print(f"Patents processed: {n:,}", flush=True)
    if len(patents) != EXPECTED_PATENTS:
        raise h.StepError(f"Expected {EXPECTED_PATENTS:,} patents in the date-filtered table; found {len(patents):,}")
    if not set(reviewed) <= patents:
        raise h.StepError("Some manually reviewed patents are not in the date-filtered table")

    counts["independent_patents"] = len(patents)
    counts["unique_inventor_identities_in_table"] = len(inventors)
    counts["unique_applicant_holder_identities_in_table"] = len(applicants)
    with_city = {"inventor_localities": set(), "applicant_holder_localities": set()}
    with master_path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            for column, found in with_city.items():
                if any(x and x != h.MISSING for x in r.get(column, "").split("；")):
                    found.add(r.get("veroeffentlichungsnummer", ""))
    counts["patents_with_inventor_city"] = len(with_city["inventor_localities"])
    counts["patents_with_applicant_holder_city"] = len(with_city["applicant_holder_localities"])
    with (out / "review_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(("metric", "count"))
        w.writerows(counts.items())
    print(json.dumps(dict(counts), indent=2), flush=True)


if __name__ == "__main__":
    h.run_step("Step 03 - patent master with names and localities", main)
