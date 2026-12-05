#! python3.11
"""Step 01 - Trim spaces and keep patents filed 1950-01-01 to 1990-10-02.

Reads   01_raw_data/DDR Patente_Regionaldaten GESIS_final.csv  (semicolon-separated, cp1252)
Writes  04_intermediate_data/01_time_split/
          patents_1950-01-01_to_1990-10-02.csv            the 281,852 patents used later
          patents_outside_application_date_range.csv
          patents_missing_or_invalid_application_date.csv
          row_disposition.csv                              where every source row went
          run_manifest.json

The raw file is never modified. Spaces at the start and end of every field are removed.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import date, datetime
from pathlib import Path

import pipeline_helpers as h

ENCODING = "cp1252"
START = date(1950, 1, 1)
END = date(1990, 10, 2)
DATE_COLUMN = "anmeldedatum"
ID_COLUMN = "veroeffentlichungsnummer"


def parse_date(raw: str) -> date | None:
    value = (raw or "").strip()
    if not value:
        return None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    source = h.require(h.GESIS_TABLE)
    output_dir = h.fresh_folder(h.STEP01_DIR)
    names = {
        "in_range": h.FILTERED_PATENTS.name,
        "out_of_range": "patents_outside_application_date_range.csv",
        "invalid_date": "patents_missing_or_invalid_application_date.csv",
        "disposition": "row_disposition.csv",
        "manifest": "run_manifest.json",
    }
    outputs = {key: output_dir / name for key, name in names.items()}

    counts = {
        "input_rows": 0,
        "in_range_rows": 0,
        "out_of_range_rows": 0,
        "missing_or_invalid_date_rows": 0,
        "blank_rows_skipped": 0,
        "header_fields_trimmed": 0,
        "data_fields_trimmed": 0,
    }
    min_date: date | None = None
    max_date: date | None = None
    source_rows = 1  # CSV header is row 1.

    with source.open("r", encoding=ENCODING, newline="") as stream:
        reader = csv.reader(stream, delimiter=";")
        raw_header = next(reader, None)
        if not raw_header:
            raise h.StepError("Input CSV is empty or has no header.")
        header = [value.strip() for value in raw_header]
        counts["header_fields_trimmed"] = sum(a != b for a, b in zip(raw_header, header))
        normalized = [name.lower() for name in header]
        if not all(header) or len(set(normalized)) != len(normalized):
            raise h.StepError("Header contains a blank or duplicate column name after trimming.")
        if DATE_COLUMN not in normalized or ID_COLUMN not in normalized:
            raise h.StepError(f"Required columns not found: {DATE_COLUMN}, {ID_COLUMN}")
        date_idx, id_idx = normalized.index(DATE_COLUMN), normalized.index(ID_COLUMN)
        with outputs["in_range"].open("w", encoding="utf-8-sig", newline="") as f_in, \
             outputs["out_of_range"].open("w", encoding="utf-8-sig", newline="") as f_out, \
             outputs["invalid_date"].open("w", encoding="utf-8-sig", newline="") as f_invalid, \
             outputs["disposition"].open("w", encoding="utf-8-sig", newline="") as f_audit:
            writers = [csv.writer(f, delimiter=";") for f in (f_in, f_out, f_invalid)]
            for writer in writers:
                writer.writerow(header)
            audit = csv.writer(f_audit)
            audit.writerow(["source_csv_row", "publication_number", "application_date_raw", "disposition"])

            for row in reader:
                source_rows += 1
                cleaned = [value.strip() for value in row]
                if not any(cleaned):
                    counts["blank_rows_skipped"] += 1
                    continue
                if len(row) != len(header):
                    raise ValueError(f"CSV row {source_rows} has {len(row)} fields; expected {len(header)}.")
                counts["input_rows"] += 1
                counts["data_fields_trimmed"] += sum(before != after for before, after in zip(row, cleaned))

                raw_date = cleaned[date_idx]
                parsed = parse_date(raw_date)
                if parsed is None:
                    writers[2].writerow(cleaned)
                    counts["missing_or_invalid_date_rows"] += 1
                    disposition = "missing_or_invalid_date"
                elif START <= parsed <= END:
                    writers[0].writerow(cleaned)
                    counts["in_range_rows"] += 1
                    min_date = parsed if min_date is None or parsed < min_date else min_date
                    max_date = parsed if max_date is None or parsed > max_date else max_date
                    disposition = "in_range"
                else:
                    writers[1].writerow(cleaned)
                    counts["out_of_range_rows"] += 1
                    disposition = "out_of_range"
                audit.writerow([source_rows, cleaned[id_idx], raw_date, disposition])

    manifest = {
        "stage": "01_trim_whitespace_and_time_split",
        "python": sys.version.split()[0],
        "dependencies": "Python standard library only",
        "input": str(source),
        "input_sha256": sha256(source),
        "input_encoding": ENCODING,
        "delimiter": ";",
        "whitespace_cleaning": "str.strip() on column names and every field; internal spaces are preserved",
        "date_column": DATE_COLUMN,
        "publication_id_column": ID_COLUMN,
        "date_start_inclusive": START.isoformat(),
        "date_end_inclusive": END.isoformat(),
        "date_formats_accepted": ["DD.MM.YYYY", "YYYY-MM-DD", "DD/MM/YYYY", "YYYY/MM/DD"],
        "date_min_in_range": min_date.isoformat() if min_date else None,
        "date_max_in_range": max_date.isoformat() if max_date else None,
        "counts": counts,
        "outputs": {key: str(path) for key, path in outputs.items() if key != "manifest"},
        "rule": "The raw source is not modified. Each nonblank row is trimmed and then written to exactly one date disposition output.",
    }
    outputs["manifest"].write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts, "output_dir": str(output_dir)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    h.run_step("Step 01 - date filter", main)