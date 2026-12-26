from pathlib import Path
import csv,gzip,json,copy
from jsonschema import Draft202012Validator
schema=json.loads(Path("country-detail.schema.json").read_text())
Draft202012Validator.check_schema(schema);v=Draft202012Validator(schema)
ledger=json.load(gzip.open("/tmp/livs-w101-country/country-ledger.json.gz")); original={r["country_id"]:r for r in ledger["rows"]}
ids=set("N08 N06 N12 N15 N18 N21 N25 N28".split())
with Path("W69-reference-rows.tsv").open() as f: motifs={r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
seeds=json.loads(Path("country-detail-seeds.json").read_text())
checks=[]
def check(name,result,expected=True): checks.append({"name":name,"passed":result==expected})
def readfield(row,field):
    for part in field.split("."):row=row[part]
    return row
def check_row(row):
    if not v.is_valid(row):return False
    source=original.get(row["country_id"])
    if source is None:return False
    c=source["geography"]["continental_survey"]
    if c is None or row["continent_source"]!=c["region"] or row["continent_id"]!=c["region"][:2]:return False
    if row["source_commit"]!=ledger["source_commit"] or row["source_revision"]!=source["revision"]:return False
    if len(set(x["category"] for x in row["reference_coverage"]))!=10:return False
    refs=source["refs"]
    for section in row["sections"].values():
        for claim in section["claims"]:
            if claim["status"]=="source_candidate":
                if len(claim["sources"])<1 or claim["value"] is None:return False
                for ref in claim["sources"]:
                    k=ref["catalog_key"];raw=ref["raw_key"]
                    if k=="WORLD101-C-v1":
                        if raw!=source["country_id"]:return False
                    elif not any(x["source"]==k and x["source_key"]==raw for x in refs.values()):return False
                    try:
                        if readfield(source,ref["ledger_field"])!=claim["value"]:return False
                    except KeyError:return False
            if claim["status"]=="unknown" and claim["value"] is not None:return False
    for category in row["reference_coverage"]:
        for entry in category["entries"]:
            if entry["origin"]=="existing_W69_motif":
                if not entry["sources"] or motifs[row["country_id"]]["motif"]!=entry["referent_name"]:return False
            if entry["origin"]=="new_real_reference_proposal" and (not entry["reference_url"] or not entry["fictional_transformation"]):return False
            if entry["origin"]=="original_no_analogue" and not entry["fictional_transformation"]:return False
    return True
check("172 source IDs unique",len(original)==172==len(ledger["rows"]))
check("8 representative IDs exactly",len(seeds)==8 and {r["country_id"] for r in seeds}==ids)
check("six continents covered",{r["continent_id"] for r in seeds}==set("C1 C2 C3 C4 C5 C6".split()))
check("all eight source W69 motif rows",set(motifs)==ids)
for r in seeds:
    check(r["country_id"]+":schema+candidate refs",check_row(r))
    check(r["country_id"]+":W69 country motif retained",r["reference_coverage"][0]["entries"][0]["referent_name"]==motifs[r["country_id"]]["motif"])
    check(r["country_id"]+":ten content sections",len(r["sections"])==10)
    check(r["country_id"]+":all ten reference categories",len(r["reference_coverage"])==10)
    check(r["country_id"]+":population arithmetic",original[r["country_id"]]["people"]["urban_candidate"]+original[r["country_id"]]["people"]["rural_candidate"]==original[r["country_id"]]["people"]["population_candidate"])
with Path("country-expansion-index.csv").open() as f: expansion=list(csv.DictReader(f))
check("expansion index exactly source IDs",len(expansion)==172 and {r["country_id"] for r in expansion}==set(original))
check("expansion 8+22+142",sum(r["expansion_group"]=="representative8" for r in expansion)==8 and sum(r["expansion_group"]=="other_named" for r in expansion)==22 and sum(r["expansion_group"]=="unresolved_P" for r in expansion)==142)
check("no formal or runtime adoption",all(r["formal_adoption"]=="False" and r["runtime_status"]=="not_generated" for r in expansion))
def bad(label,fn):
    r=copy.deepcopy(seeds[0]);fn(r);check(label,check_row(r),False)
bad("wrong country ID",lambda r:r.update(country_id="N31"))
bad("wrong region",lambda r:r.update(continent_id="C5"))
bad("formal adoption denied",lambda r:r.update(formal_adoption=True))
bad("wrong revision",lambda r:r.update(source_revision=2))
bad("missing content section",lambda r:r["sections"].pop("daily_life"))
bad("source candidate altered",lambda r:r["sections"]["settlements"]["claims"][0].update(value=1))
bad("unknown value zero forbidden",lambda r:r["sections"]["settlements"]["claims"][0].update(status="unknown",value=0))
bad("duplicate reference category",lambda r:r["reference_coverage"][1].update(category="country"))
bad("invented known W69 motif",lambda r:r["reference_coverage"][0]["entries"][0].update(referent_name="made-up referent"))
bad("mark runtime generated forbidden",lambda r:r["gate"].update(C4="generated"))
bad("runtime field prohibited",lambda r:r.update(runtime_person_ids=["liv:1"]))
bad("new real ref without evidence",lambda r:r["reference_coverage"][0]["entries"][0].update(origin="new_real_reference_proposal",reference_url=None))
report={"scope":"shape, existing source linkage, coverage and negative draft gates; no country content or runtime acceptance","count":len(checks),"passed":sum(x["passed"] for x in checks),"failed":sum(not x["passed"] for x in checks),"checks":checks}
Path("validation-results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in report.items() if k!="checks"})
assert report["failed"]==0
