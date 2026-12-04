#! python3.11
"""Step 04 - Match each stated locality to a 1989 DDR or BRD municipality (exact names only).

Reads   04_intermediate_data/03_patent_master/patent_master.csv
        02_reference_data/ddr_municipalities_1989.csv, brd_municipalities_1989.csv,
        historical_modern_crosswalk.csv
Writes  04_intermediate_data/04_historical_geography/
          DDR_1989_Geography_raw_first.csv            one row per patent, one slot per person
          DDR_Modern_Germany_Crosswalk_raw_first.csv  the same slots with modern codes
          entity_geography_evidence.csv               one row per person/organisation
          ambiguous_place_matches.csv                 names matching several municipalities
          run_manifest.json

The publication list and the GESIS columns of this table are what step 05 builds on.
"""
from __future__ import annotations
import csv,hashlib,json,re,sys,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
import pipeline_helpers as h
ROOT=h.ROOT
DDR=h.DDR_MUNICIPALITIES_1989
BRD=h.BRD_MUNICIPALITIES_1989
CROSS=h.HISTORICAL_MODERN_CROSSWALK
MAX_SLOTS=24




def fold(v):
    s=unicodedata.normalize("NFKD",str(v or "").casefold().replace("ß","ss"))
    return "".join(c for c in s if c.isalnum())

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def read(path,delimiter=","):
    with path.open(encoding="utf-8-sig",newline="") as f: yield from csv.DictReader(f,delimiter=delimiter)
def code_hint(raw):
    hits=re.findall(r"(?i)(?<![A-Z])(?:DD|DDR|WD|BRD|DE|DT)(?![A-Z])",raw or "")
    for c in reversed(hits):
        x=c.upper()
        if x in {"DD","DDR"}: return "DDR"
        if x in {"WD","BRD"}: return "BRD"
        if x in {"DE","DT"}: return "GERMANY_UNRESOLVED"
    return ""
def csvout(path,header,rows,delimiter=","):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=delimiter);w.writerow(header);w.writerows(rows)
def observed_max_slots(path):
    maximum=0
    with path.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f,delimiter=";"):
            count=sum(bool(x.strip()) for key in ('inventor_names','applicant_holder_names') for x in row.get(key, "").split("；"))
            maximum=max(maximum,count)
    return maximum
def build_indexes():
    ddr=defaultdict(list);brd=defaultdict(list)
    for r in read(DDR):
        name=(r.get("GEN") or "").strip(); tgs=(r.get("TGS") or "").strip()
        if not name or len(tgs)!=6: continue
        item={"country":"DDR","municipality":name,"ags":(r.get("AGS") or "").strip(),"tgs":tgs,
              "county":(r.get("Kreis") or "").strip(),"district":(r.get("Bezirk_Bundesland") or "").strip(),
              "county_code":tgs[:4],"district_code":tgs[:2],"source":"ddr_municipalities_1989.csv"}
        ddr[fold(name)].append(item)
    for r in read(BRD):
        if r.get("reference_date")!="1989-12-31" or r.get("verification_status")!="VERIFIED": continue
        name=(r.get("place_name") or r.get("gemeinde") or "").strip()
        if not name: continue
        country="WEST_BERLIN" if r.get("country")=="West-Berlin" else "BRD"
        item={"country":country,"municipality":(r.get("gemeinde") or name).strip(),
              "ags":(r.get("gemeinde_ags_1989") or "").strip(),"tgs":"",
              "county":(r.get("kreis") or "").strip(),"district":(r.get("regierungsbezirk") or "").strip(),
              "state":(r.get("bundesland") or "").strip(),"county_code":(r.get("kreis_code") or "").strip(),
              "district_code":(r.get("regierungsbezirk_code") or "").strip(),"source":"brd_municipalities_1989.csv"}
        for alias in {name,(r.get("gemeinde") or "").strip(),*(x.strip() for x in (r.get("alternative_names") or "").split("|"))}:
            if alias: brd[fold(alias)].append(item)
    cross={}
    for r in read(CROSS):
        if r.get("modern_AGS") and r.get("TGS"):
            cross[r["TGS"]]=(r["modern_AGS"],r.get("modern_Kreis_AGS", ""),r.get("modern_code_verification_status", ""))
    return ddr,brd,cross

def main():
    source=h.require(h.PATENT_MASTER,"03_rebuild_patent_master.py")
    for f in (DDR,BRD,CROSS): h.require(f)
    out=h.fresh_folder(h.STEP04_DIR)
    wide=out/"DDR_1989_Geography_raw_first.csv";cross_out=out/"DDR_Modern_Germany_Crosswalk_raw_first.csv"
    detail=out/"entity_geography_evidence.csv";candidates=out/"ambiguous_place_matches.csv"
    global MAX_SLOTS
    MAX_SLOTS=observed_max_slots(source)
    ddr,brd,cross=build_indexes();counts=Counter();status_counts=Counter();patents=set();
    with source.open(encoding="utf-8-sig",newline="") as fin, wide.open("w",encoding="utf-8-sig",newline="") as fh, cross_out.open("w",encoding="utf-8-sig",newline="") as fm, detail.open("w",encoding="utf-8-sig",newline="") as fd, candidates.open("w",encoding="utf-8-sig",newline="") as fc:
        reader=csv.DictReader(fin,delimiter=";"); original=list(reader.fieldnames[:24])
        geo_fields=[]; modern_fields=[]
        for i in range(1,MAX_SLOTS+1):
            geo_fields += [f"geo_{i}_{x}" for x in ("role","DDR_Gemeinde","DDR_admin_level_selected","DDR_admin_code_selected","DDR_Kreis_1989","DDR_Bezirk_1989","DDR_TGS_1989","location_source","location_evidence")]
            modern_fields += [f"geo_{i}_{x}" for x in ("role","DDR_Gemeinde_1989","modern_Gemeinde","modern_AGS","modern_Kreis_AGS","modern_crosswalk_status","modern_crosswalk_source")]
        wh=csv.DictWriter(fh,fieldnames=original+geo_fields,extrasaction="ignore");wh.writeheader()
        mh=csv.DictWriter(fm,fieldnames=original+modern_fields,extrasaction="ignore");mh.writeheader()
        dh=csv.writer(fd);dh.writerow(("veroeffentlichungsnummer","role","subject_order","name","raw_city","matched_country","Gemeinde_1989","AGS_1989","TGS_1989","Kreis_1989","Bezirk_or_state_1989","match_status","match_rule","source_file","raw_field_evidence","candidate_locations"))
        ch=csv.writer(fc);ch.writerow(("veroeffentlichungsnummer","role","subject_order","name","raw_city","country_hint","candidate_locations","evidence"))
        for n,row in enumerate(reader,1):
            pid=(row.get("veroeffentlichungsnummer") or "").strip()
            if not pid or pid in patents:raise ValueError(f"Missing or duplicate publication id on row {n}: {pid}")
            patents.add(pid);wrow={k:row.get(k,"") for k in original};mrow={k:row.get(k,"") for k in original};slot=0
            for role,keyname,keycity,field in (("Inventor",'inventor_names','inventor_localities',"erfinder"),("Applicant_or_Holder",'applicant_holder_names','applicant_holder_localities',"anmelderinhaber")):
                names=[x.strip() for x in (row.get(keyname, "") or "").split("；")];cities=[x.strip() for x in (row.get(keycity, "") or "").split("；")]
                hint=code_hint(row.get(field,""))
                for order,name in enumerate(names,1):
                    if not name:continue
                    if slot>=MAX_SLOTS:counts["entities_beyond_24_slots"]+=1;continue
                    city=cities[order-1] if order-1<len(cities) else ""
                    slot+=1; match=[]; status="NO_CITY" if not city or city=="[MISSING]" else "NO_EXACT_MATCH"
                    if city and city!="[MISSING]":
                        key=fold(city)
                        candidates0=list(ddr.get(key,()))+list(brd.get(key,()))
                        if hint in {"DDR","BRD"}: candidates0=[x for x in candidates0 if x["country"]==hint]
                        elif hint=="GERMANY_UNRESOLVED": pass
                        # collapse Ortsteil duplicates that map to the same municipality/admin unit
                        unique={(x["country"],x["ags"],x["municipality"],x["county"],x.get("district",x.get("state",""))):x for x in candidates0}
                        match=list(unique.values())
                        if len(match)==1:status="EXACT_1989_NAME"
                        elif len(match)>1:status="AMBIGUOUS_EXACT_NAME"
                    if status=="EXACT_1989_NAME":
                        x=match[0]; country=x["country"]; municipality=x["municipality"]; ags=x["ags"]; tgs=x["tgs"]; county=x["county"]; district=x.get("district","") or x.get("state","");
                        admincode=tgs or ags; counts[country+"_exact_city_entities"]+=1
                        if tgs in cross:
                            modernags,modernkreis,modernstatus=cross[tgs]
                        else:modernags=modernkreis=modernstatus=""
                        if country!="DDR" and ags: modernags="" # the 1989 AGS is not assumed to be a 2025 AGS
                        source_file=x["source"]
                    else:
                        country=municipality=ags=tgs=county=district=admincode=modernags=modernkreis=modernstatus=source_file=""
                        if status=="AMBIGUOUS_EXACT_NAME":
                            candidate_json=json.dumps([{k:v for k,v in x.items() if k!="source"} for x in match],ensure_ascii=False)
                            ch.writerow((pid,role,order,name,city,hint,candidate_json,row.get(field,"")))
                    status_counts[status]+=1
                    evidence=row.get(field,"")
                    dh.writerow((pid,role,order,name,city,country,municipality,ags,tgs,county,district,status,
                                 "exact normalized 1989 municipality/place name" if status=="EXACT_1989_NAME" else "none",
                                 source_file,evidence,json.dumps(match,ensure_ascii=False)))
                    i=slot; vals={"role":role,"DDR_Gemeinde":municipality or (city if city!="[MISSING]" else ""),"DDR_admin_level_selected":"Gemeinde" if status=="EXACT_1989_NAME" else "",
                        "DDR_admin_code_selected":admincode,"DDR_Kreis_1989":county,"DDR_Bezirk_1989":district if country=="DDR" else "",
                        "DDR_TGS_1989":tgs,"location_source":source_file,"location_evidence":evidence}
                    for k,v in vals.items():wrow[f"geo_{i}_{k}"]=v
                    modernvals={"role":role,"DDR_Gemeinde_1989":municipality or (city if city!="[MISSING]" else ""),"modern_Gemeinde":"","modern_AGS":modernags,
                        "modern_Kreis_AGS":modernkreis,"modern_crosswalk_status":modernstatus,"modern_crosswalk_source":"historical_modern_crosswalk.csv" if modernags else ""}
                    for k,v in modernvals.items():mrow[f"geo_{i}_{k}"]=v
                    counts[role+"_entity_rows"]+=1
            wh.writerow(wrow);mh.writerow(mrow)
            if n%50000==0:print(f"Geography rows processed: {n:,}",flush=True)
    manifest={"stage":"04_raw_first_1989_geography","python":sys.version.split()[0],"dependencies":"Python standard library",
      "input":str(source),"input_rows":len(patents),"references":{"DDR":str(DDR),"BRD":str(BRD),"historic_modern_crosswalk":str(CROSS),"DDR_reference_date":"1989-12-31"},
      "parameters":{"matching":"normalized exact name, filtered by explicit DDR/BRD code when present","fuzzy":"disabled","same_name_inference":"not applied here","max_entity_slots_per_patent":MAX_SLOTS},
      "input_sha256":{str(x.relative_to(ROOT) if x.is_relative_to(ROOT) else x):sha(x) for x in (source,DDR,BRD,CROSS,Path(__file__))},
      "outputs":{"historical":str(wide),"modern_crosswalk":str(cross_out),"entity_evidence":str(detail),"ambiguous_candidates":str(candidates)},
      "output_rows":{"historical":len(patents),"modern_crosswalk":len(patents),"entity_evidence":sum(status_counts.values()),"ambiguous_candidates":status_counts["AMBIGUOUS_EXACT_NAME"]},
      "counts":{"patents":len(patents),"entity_match_status":dict(status_counts),"by_role_country":dict(counts)}}
    (out/"run_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(manifest["counts"],ensure_ascii=False,indent=2))
if __name__=="__main__":h.run_step("Step 04 - 1989 geography",main)
