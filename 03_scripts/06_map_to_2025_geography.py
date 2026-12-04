#! python3.11
"""Step 06 - Map every historical DDR location to the municipalities and Kreise of 31 Dec 2025.

Reads   04_intermediate_data/05_report_inputs/  (the two tables written by step 05)
        02_reference_data/GV100_2025-12-31.xlsx (official 2025 German municipality directory)
Writes  05_cleaned_data/
          inventor_fine_to_modern_2025-12-31.csv          inventors -> 2025 municipality (or Kreis)
          applicant_holder_fine_to_modern_2025-12-31.csv  applicants/holders -> 2025 municipality (or Kreis)
          inventor_county_to_modern_2025-12-31.csv        inventors -> 2025 Kreis
          applicant_holder_county_to_modern_2025-12-31.csv applicants/holders -> 2025 Kreis
          four_modern_geography_tables_manifest.json

Matching order: the official code crosswalk first, then an exact name match within the modern
Bundesland of the historical Bezirk. No fuzzy matching. When neither works, the record falls
back to the Bundesland. Other files in 05_cleaned_data are left untouched.

At the end the step prints the report's GDR coverage table and checks the four tables against
expected_sha256.json.
"""

import csv
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import pipeline_helpers as h

TABLE_NAMES = ("inventor_fine_to_modern_2025-12-31.csv", "applicant_holder_fine_to_modern_2025-12-31.csv",
               "inventor_county_to_modern_2025-12-31.csv", "applicant_holder_county_to_modern_2025-12-31.csv")
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
BEZIRK_TO_LAND = {
    "Rostock": "Mecklenburg-Vorpommern", "Schwerin": "Mecklenburg-Vorpommern",
    "Neubrandenburg": "Mecklenburg-Vorpommern",
    "Potsdam": "Brandenburg", "Frankfurt": "Brandenburg", "Frankfurt (Oder)": "Brandenburg",
    "Cottbus": "Brandenburg",
    "Magdeburg": "Sachsen-Anhalt", "Halle": "Sachsen-Anhalt",
    "Leipzig": "Sachsen", "Dresden": "Sachsen", "Karl-Marx-Stadt": "Sachsen",
    "Chemnitz": "Sachsen",
    "Erfurt": "Thüringen", "Gera": "Thüringen", "Suhl": "Thüringen",
    "Berlin": "Berlin", "East Berlin": "Berlin",
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def norm(value):
    value = unicodedata.normalize("NFKD", value or "").replace("ß", "ss")
    value = "".join(c for c in value if not unicodedata.combining(c)).lower()
    value = re.sub(r"\b(kreisfreie stadt|stadtkreis|landkreis|kreis|stadt)\b", " ", value)
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def xlsx_strings(z):
    name = "xl/sharedStrings.xml"
    if name not in z.namelist():
        return []
    root = ET.fromstring(z.read(name))
    return ["".join(t.text or "" for t in si.findall(".//m:t", NS))
            for si in root.findall("m:si", NS)]


def xlsx_sheet(z, strings, sheet_name):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
    target = None
    for sh in wb.findall("m:sheets/m:sheet", NS):
        if sh.attrib["name"] == sheet_name:
            target = targets[sh.attrib["{" + NS["r"] + "}id"]]
            break
    if not target:
        raise ValueError(f"Worksheet not found: {sheet_name}")
    target = target.lstrip("/")
    if not target.startswith("xl/"):
        target = "xl/" + target
    root = ET.fromstring(z.read(target))
    for row in root.findall(".//m:sheetData/m:row", NS):
        values = {}
        for cell in row.findall("m:c", NS):
            ref = cell.attrib.get("r", "")
            col = re.match(r"[A-Z]+", ref).group(0)
            v = cell.find("m:v", NS)
            value = v.text if v is not None else ""
            if cell.attrib.get("t") == "s" and value:
                value = strings[int(value)]
            elif cell.attrib.get("t") == "inlineStr":
                value = "".join(t.text or "" for t in cell.findall(".//m:t", NS))
            values[col] = value
        yield values


def load_modern_gazetteer(path):
    municipalities, counties, states = [], {}, {}
    with zipfile.ZipFile(path) as z:
        strings = xlsx_strings(z)
        for row in xlsx_sheet(z, strings, "Onlineprodukt_Gemeinden31122025"):
            typ = row.get("A", "")
            land, rb, kreis = row.get("C", ""), row.get("D", ""), row.get("E", "")
            name = row.get("H", "").strip()
            if typ == "10" and land and name:
                states[land.zfill(2)] = name
            elif typ == "40" and land and name:
                code = land.zfill(2) + rb.zfill(1) + kreis.zfill(2)
                counties[code] = {"code": code, "name": name, "land_code": land.zfill(2),
                                  "land": states.get(land.zfill(2), "")}
            elif typ == "60" and land and kreis and row.get("G") and name:
                land_code, rb_code, kreis_code = land.zfill(2), rb.zfill(1), kreis.zfill(2)
                county_code = land_code + rb_code + kreis_code
                ags = county_code + row["G"].zfill(3)
                municipalities.append({
                    "ags": ags, "name": name, "county_code": county_code,
                    "county": counties.get(county_code, {}).get("name", ""),
                    "land_code": land_code, "land": states.get(land_code, ""),
                })
    for item in municipalities:
        item["norm"] = norm(item["name"])
    for item in counties.values():
        item["norm"] = norm(item["name"])
    return municipalities, list(counties.values()), states


def build_outputs(args):
    args.out_dir.mkdir(parents=True, exist_ok=True)
    municipalities, counties, states = load_modern_gazetteer(args.gazetteer)
    mun_by_ags = {m["ags"]: m for m in municipalities}
    mun_exact = defaultdict(list)
    county_exact = defaultdict(list)
    for m in municipalities:
        mun_exact[(m["norm"], m["land"])].append(m)
    for c in counties:
        county_exact[(c["norm"], c["land"])].append(c)
    mun_match_cache, county_match_cache = {}, {}

    def cached_match(name, land, kind):
        """Exact name match: first within the Bundesland, otherwise across Germany."""
        cache = mun_match_cache if kind == "municipality" else county_match_cache
        entries = municipalities if kind == "municipality" else counties
        exact_index = mun_exact if kind == "municipality" else county_exact
        key = (norm(name), land)
        if key in cache:
            return cache[key]
        scoped = exact_index.get(key, []) if land else []
        if len(scoped) == 1:
            result = (scoped[0], "Exact name", 1.0)
        elif len(scoped) > 1:
            result = (None, "Ambiguous exact name", 1.0)
        else:
            pool = [e for e in entries if not land or e.get("land") == land]
            if not pool:
                pool = entries
            exact = [e for e in pool if e["norm"] == key[0]]
            result = (exact[0], "Exact name", 1.0) if len(exact) == 1 else (
                (None, "Ambiguous exact name", 1.0) if exact else (None, "No exact name", 0.0))
        cache[key] = result
        return result

    outputs = {
        "fine_inventor": args.out_dir / TABLE_NAMES[0],
        "fine_applicant": args.out_dir / TABLE_NAMES[1],
        "county_inventor": args.out_dir / TABLE_NAMES[2],
        "county_applicant": args.out_dir / TABLE_NAMES[3],
    }
    counts = {k: Counter() for k in outputs}
    match_methods = {k: Counter() for k in outputs}
    hist_f = args.historical.open(encoding="utf-8-sig", newline="")
    mod_f = args.modern.open(encoding="utf-8-sig", newline="")
    hist_reader, mod_reader = csv.DictReader(hist_f), csv.DictReader(mod_f)
    original_fields = hist_reader.fieldnames[:24]
    slot_count = max((int(m.group(1)) for field in hist_reader.fieldnames
                      if (m := re.match(r"geo_(\d+)_role$", field))), default=0)
    extra = ["location_slot", "role", "DDR_Gemeinde_1989", "DDR_admin_level_selected",
             "DDR_admin_code_selected", "DDR_Kreis_1989", "DDR_Bezirk_1989", "DDR_TGS_1989",
             "location_source", "location_evidence", "modern_admin_level_2025_12_31",
             "modern_unit_name_2025_12_31", "modern_AGS_2025_12_31",
             "modern_Kreis_name_2025_12_31", "modern_Kreis_AGS_2025_12_31",
             "modern_Bundesland_2025_12_31", "match_method", "name_similarity"]
    writers, streams = {}, {}
    for key, path in outputs.items():
        s = path.open("w", encoding="utf-8-sig", newline="")
        streams[key] = s
        w = csv.DictWriter(s, fieldnames=original_fields + extra, extrasaction="ignore")
        w.writeheader()
        writers[key] = w

    coverage = defaultdict(set)
    for hrow, mrow in zip(hist_reader, mod_reader, strict=True):
        pid = hrow["veroeffentlichungsnummer"].strip()
        base = {k: hrow.get(k, "") for k in original_fields}
        seen_fine, seen_county = {"Inventor": set(), "Applicant_or_Holder": set()}, {"Inventor": set(), "Applicant_or_Holder": set()}
        for i in range(1, slot_count + 1):
            role = hrow.get(f"geo_{i}_role", "")
            if role not in ("Inventor", "Applicant_or_Holder"):
                continue
            coverage[hrow.get(f"geo_{i}_DDR_admin_level_selected", ""), role].add(pid)
            place = hrow.get(f"geo_{i}_DDR_Gemeinde", "").strip()
            level = hrow.get(f"geo_{i}_DDR_admin_level_selected", "").strip()
            admin_code = hrow.get(f"geo_{i}_DDR_admin_code_selected", "").strip()
            tgs = hrow.get(f"geo_{i}_DDR_TGS_1989", "").strip()
            county_name = hrow.get(f"geo_{i}_DDR_Kreis_1989", "").strip()
            bezirk = hrow.get(f"geo_{i}_DDR_Bezirk_1989", "").strip()
            if not any((place, county_name, bezirk, tgs, admin_code)):
                continue
            land = BEZIRK_TO_LAND.get(bezirk, "")
            official_ags = (mrow.get(f"geo_{i}_modern_AGS", "") or "").strip()
            official_kreis = (mrow.get(f"geo_{i}_modern_Kreis_AGS", "") or "").strip()
            modern_mun = mun_by_ags.get(official_ags)
            if modern_mun:
                mun_method, mun_score = "Existing crosswalk", 1.0
            elif place:
                modern_mun, mun_method, mun_score = cached_match(place, land, "municipality")
            else:
                modern_mun, mun_method, mun_score = None, "No municipality in source", 0.0

            modern_county = next((c for c in counties if c["code"] == official_kreis[:5]), None) if official_kreis else None
            if modern_county:
                county_method, county_score = "Existing crosswalk", 1.0
            elif county_name:
                modern_county, county_method, county_score = cached_match(county_name, land, "county")
            else:
                modern_county, county_method, county_score = None, "No county in source", 0.0
            if modern_mun and not modern_county:
                modern_county = next((c for c in counties if c["code"] == modern_mun["county_code"]), None)
                if modern_county:
                    county_method, county_score = "County from matched municipality", mun_score

            modern_land = (modern_mun or modern_county or {}).get("land", "") or land
            fine_unit = modern_mun or modern_county
            if fine_unit:
                fine_level = "Gemeinde" if modern_mun else "Kreis"
                fine_name = fine_unit["name"]
                fine_ags = fine_unit.get("ags", fine_unit.get("code", ""))
                fine_method, fine_score = (mun_method, mun_score) if modern_mun else (county_method, county_score)
            elif modern_land:
                state_code = next((k for k, v in states.items() if v == modern_land), "")
                fine_level, fine_name, fine_ags = "Bundesland", modern_land, state_code
                fine_method, fine_score = "Historical Bezirk to modern Bundesland", 0.0
            else:
                fine_level, fine_name, fine_ags = "Unmatched", "", ""
                fine_method, fine_score = "No modern match", 0.0

            common = {
                "location_slot": i, "role": role, "DDR_Gemeinde_1989": place,
                "DDR_admin_level_selected": level, "DDR_admin_code_selected": admin_code,
                "DDR_Kreis_1989": county_name, "DDR_Bezirk_1989": bezirk,
                "DDR_TGS_1989": tgs,
                "location_source": hrow.get(f"geo_{i}_location_source", ""),
                "location_evidence": hrow.get(f"geo_{i}_location_evidence", ""),
            }
            for kind, prefix in (("fine", "fine"), ("county", "county")):
                key = f"{prefix}_{'inventor' if role == 'Inventor' else 'applicant'}"
                if kind == "fine":
                    level_out, name_out, ags_out = fine_level, fine_name, fine_ags
                    method, score = fine_method, fine_score
                    sig = (pid, fine_level, fine_ags or norm(fine_name))
                    seen = seen_fine[role]
                else:
                    if modern_county:
                        level_out, name_out, ags_out = "Kreis", modern_county["name"], modern_county["code"]
                        method, score = county_method, county_score
                    elif modern_land:
                        level_out, name_out, ags_out = "Bundesland", modern_land, next((k for k, v in states.items() if v == modern_land), "")
                        method, score = "Bezirk to Bundesland fallback", 0.0
                    else:
                        level_out, name_out, ags_out, method, score = "Unmatched", "", "", "No modern match", 0.0
                    sig = (pid, level_out, ags_out or norm(name_out))
                    seen = seen_county[role]
                if sig in seen:
                    continue
                seen.add(sig)
                outrow = dict(base)
                outrow.update(common)
                outrow.update({
                    "modern_admin_level_2025_12_31": level_out,
                    "modern_unit_name_2025_12_31": name_out,
                    "modern_AGS_2025_12_31": ags_out if level_out == "Gemeinde" else "",
                    "modern_Kreis_name_2025_12_31": modern_county["name"] if modern_county else "",
                    "modern_Kreis_AGS_2025_12_31": modern_county["code"] if modern_county else "",
                    "modern_Bundesland_2025_12_31": modern_land,
                    "match_method": method,
                    "name_similarity": f"{score:.3f}" if score else "",
                })
                writers[key].writerow(outrow)
                counts[key]["rows"] += 1
                match_methods[key][method] += 1

    hist_f.close(); mod_f.close()
    for stream in streams.values():
        stream.close()
    summary = {
        "python": sys.version.split()[0], "dependencies": "Python standard library",
        "reference_date": "2025-12-31",
        "inputs": {str(p.relative_to(h.ROOT)): sha256(p) for p in (args.historical, args.modern, args.gazetteer)},
        "outputs": {k: {"path": str(v.relative_to(h.ROOT)), "rows": counts[k]["rows"], "match_methods": match_methods[k]}
                    for k, v in outputs.items()},
        "rules": {
            "fine_table": "Use the official municipality crosswalk, then an exact name match within the modern Bundesland mapped from the historical Bezirk; fall back to the matched Kreis or the Bundesland.",
            "county_table": "Aggregate each publication and role to the modern Kreis when possible; Bezirk-only or unmatched county records fall back to the Bundesland.",
            "fuzzy_matching": False,
            "manual_verification": False,
            "warning": "Name-based matches have not been manually verified. Historical boundaries may differ from 2025 boundaries.",
        },
    }
    (args.out_dir / "four_modern_geography_tables_manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for key, path in outputs.items():
        print(f"  {path.relative_to(h.ROOT)}: {counts[key]['rows']:,} rows")
    return coverage


# GDR rows of the report's coverage table: patents with a located inventor and/or applicant/holder.
REPORT_TABLE = {
    "GDR - Municipality level":     ({"Gemeinde"},                   (163269, 126403, 140352, 103486)),
    "GDR - County level or finer":  ({"Gemeinde", "Kreis"},          (163418, 126546, 140466, 103594)),
    "GDR - Bezirk level or finer":  ({"Gemeinde", "Kreis", "Bezirk"}, (164098, 127275, 140915, 104092)),
}


def print_report_table(coverage):
    print("\nHistorical coverage (number of patents), as in the report:")
    print(f"  {'':<30}{'Any party':>11}{'Inventors':>11}{'Applicants':>12}{'Both':>9}   report")
    all_match = True
    for label, (levels, expected) in REPORT_TABLE.items():
        inventors = set().union(*(coverage[level, "Inventor"] for level in levels))
        applicants = set().union(*(coverage[level, "Applicant_or_Holder"] for level in levels))
        found = (len(inventors | applicants), len(inventors), len(applicants), len(inventors & applicants))
        all_match &= found == expected
        print(f"  {label:<30}{found[0]:>11,}{found[1]:>11,}{found[2]:>12,}{found[3]:>9,}   "
              f"{'same' if found == expected else 'DIFFERENT: ' + str(expected)}")
    print("  (The report's 'Germany' row also counts West German locations, which are not part of this DDR pipeline.)")
    return all_match


def check_checksums():
    expected = json.loads(h.require(h.EXPECTED_CHECKSUMS).read_text(encoding="utf-8"))
    print("\nChecksums compared with expected_sha256.json:")
    all_match = True
    for relative, value in expected.items():
        path = h.ROOT / relative
        same = path.is_file() and sha256(path) == value
        all_match &= same
        print(f"  {'identical' if same else 'DIFFERENT'}  {relative}")
    return all_match


def main():
    args = SimpleNamespace(
        historical=h.require(h.REPORT_HISTORICAL_INPUT, "05_attach_historical_evidence.py"),
        modern=h.require(h.REPORT_MODERN_INPUT, "05_attach_historical_evidence.py"),
        gazetteer=h.require(h.MODERN_GAZETTEER_2025),
        out_dir=h.FINAL_DIR,
    )
    h.FINAL_DIR.mkdir(exist_ok=True)
    for name in (*TABLE_NAMES, "four_modern_geography_tables_manifest.json"):
        (h.FINAL_DIR / name).unlink(missing_ok=True)  # replace only this step's own files
    coverage = build_outputs(args)
    report_ok = print_report_table(coverage)
    checksums_ok = check_checksums()
    print("\nRESULT:", "the report's numbers and tables are reproduced exactly."
          if report_ok and checksums_ok else "differences found - see above.")
    if not (report_ok and checksums_ok):
        raise h.StepError("The output differs from the report.")


if __name__ == "__main__":
    h.run_step("Step 06 - 2025 geography tables", main)
