#! python3.11
"""Step 02 - Check publication numbers and document links (audit only, nothing is changed).

Reads   04_intermediate_data/01_time_split/patents_1950-01-01_to_1990-10-02.csv
Writes  04_intermediate_data/02_identifier_audit/
          identifier_audit.csv   one row per patent with any flags
          identifier_issues.csv  only the flagged rows
          field_coverage.csv     how often each GESIS column is filled
          run_manifest.json
"""
from __future__ import annotations
import csv, hashlib, json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import pipeline_helpers as h
ID_RE=re.compile(r"^DD\d{12}[A-Z]\d?$",re.I)

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def docid(value):
    try:
        url=str(value or "").strip()
        if url.lower().startswith("docid="): return parse_qs(url).get("docid",[""])[0].upper()
        return parse_qs(urlsplit(url).query).get("docid",[""])[0].upper()
    except (ValueError,TypeError): return ""
def main():
    source=h.require(h.FILTERED_PATENTS,"01_filter_patents.py")
    out=h.fresh_folder(h.STEP02_DIR)
    names=("identifier_audit.csv","identifier_issues.csv","field_coverage.csv","run_manifest.json")
    counts=Counter(); duplicate_counts=Counter(); rows=[]; total=0; field_nonempty=Counter(); field_unique={}
    with source.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f,delimiter=";")
        if not reader.fieldnames: raise h.StepError("Input has no header")
        cols={x.strip().lower():x for x in reader.fieldnames}
        for req in ("veroeffentlichungsnummer","pdfurl","recherchierbarertexturl"):
            if req not in cols: raise h.StepError(f"Missing column: {req}")
        idc,pdfc,txtc=(cols[k] for k in ("veroeffentlichungsnummer","pdfurl","recherchierbarertexturl"))
        for row in reader:
            total+=1; pid=(row.get(idc) or "").strip().upper(); pdf=(row.get(pdfc) or "").strip(); txt=(row.get(txtc) or "").strip()
            for k,v in row.items():
                if v and v.strip(): field_nonempty[k]+=1
            pdfid,txtid=docid(pdf),docid(txt)
            flags=[]
            if not pid: flags.append("missing_publication_id"); counts["missing_id"]+=1
            elif not ID_RE.fullmatch(pid): flags.append("nonstandard_publication_id"); counts["nonstandard_id"]+=1
            if pid and pdf and not pdfid: flags.append("pdf_docid_unreadable"); counts["pdf_docid_unreadable"]+=1
            if pid and txt and not txtid: flags.append("text_docid_unreadable"); counts["text_docid_unreadable"]+=1
            if pid and pdfid and pdfid!=pid: flags.append("pdf_id_mismatch"); counts["pdf_id_mismatch"]+=1
            if pid and txtid and txtid!=pid: flags.append("text_id_mismatch"); counts["text_id_mismatch"]+=1
            if pdf and not txt: flags.append("text_link_missing"); counts["text_link_missing"]+=1
            rows.append([total,pid,row.get(cols.get("anmeldedatum",""),""),pdfid,txtid,";".join(flags)])
            if pid: duplicate_counts[pid]+=1
    dupids={k for k,v in duplicate_counts.items() if v>1}
    with source.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f,delimiter=";"); idc=next(c for c in reader.fieldnames if c.strip().lower()=="veroeffentlichungsnummer")
        for i,row in enumerate(reader):
            pid=(row.get(idc) or "").strip().upper()
            if pid in dupids:
                rows[i][5]=(rows[i][5]+";" if rows[i][5] else "")+"duplicate_publication_id"
    with (out/names[0]).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";"); w.writerow(["input_row","publication_number","application_date","pdf_docid","text_docid","flags"]); w.writerows(rows)
    issue_rows=[r for r in rows if r[5]]
    with (out/names[1]).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";"); w.writerow(["input_row","publication_number","application_date","pdf_docid","text_docid","flags"]); w.writerows(issue_rows)
    with (out/names[2]).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";"); w.writerow(["field","rows_nonempty","rows_missing","nonempty_share"])
        for k,n in field_nonempty.items(): w.writerow([k,n,total-n,round(n/total,6) if total else 0])
    counts["duplicate_ids"] = sum(v>1 for v in duplicate_counts.values())
    manifest={"stage":"02_identifier_audit","python":sys.version.split()[0],"dependencies":"Python standard library","input":str(source),"input_sha256":sha(source),"input_rows":total,"unique_nonempty_publication_ids":len(duplicate_counts),"rows_with_any_flag":len(issue_rows),"flags":dict(counts),"rule":"Audit only: no publication row or source value is removed or changed.","outputs":{n:str(out/n) for n in names[:3]}}
    (out/names[3]).write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"input_rows":total,"unique_ids":len(duplicate_counts),"rows_flagged":len(issue_rows),"flags":dict(counts),"output_dir":str(out)},ensure_ascii=False,indent=2))
if __name__=="__main__": h.run_step("Step 02 - identifier audit", main)
