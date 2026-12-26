import json,csv,copy
from pathlib import Path
from collections import Counter
from jsonschema import Draft202012Validator
def st(**kw):return {"type":"string","minLength":1,**kw}
def enum(*v):return {"enum":list(v)}
def nullable(v):return {"anyOf":[v,{"type":"null"}]}
def array(v):return {"type":"array","items":v,"minItems":1,"uniqueItems":True}
def obj(p):return {"type":"object","required":list(p),"properties":p,"additionalProperties":False}
def ref(k):return {"$ref":"#/$defs/"+k}
false={"const":False}
defs={}
defs["Rights"]=obj({"source_license":st(),"license_url":nullable(st()),"media_license":st(),"allow_asset_reuse":false,"note":st()})
defs["ReferenceSource"]=obj({"source_id":st(pattern="^F-[GL][0-9]{2}$"),"scope_id":st(pattern="^[GL][0-9]{2}$"),"referent_name":st(),"origin":{"const":"new_real_reference_proposal"},"source_url":st(pattern="^https://"),"retrieved_date":st(pattern="^20[0-9]{2}-[0-9]{2}-[0-9]{2}$"),"access_evidence":st(),"status":enum("partial_functional_reference","initial_functional_reference"),"observed_fact":st(),"design_fields":array(st()),"remaining_gap":st(),"rights":ref("Rights"),"original_boundary":st()})
defs["W78Ref"]=obj({"commit":st(pattern="^[0-9a-f]{40}$"),"path":{"const":"docs/design/world-brands-r01/organization-candidates.json"},"raw_key":st(),"status":{"const":"candidate_only_not_actual"}})
defs["BrandRefLink"]=obj({"schema_version":{"const":"0.1.0"},"org_id":st(),"brand_id":st(),"country_id":st(),"sector":st(),"original_product_example":st(),"original_required":st(),"W78_source":ref("W78Ref"),"W102_proposed_referents":st(),"W102_original_status":st(),"source_ids":array(st(pattern="^F-[GL][0-9]{2}$")),"reference_granularity":enum("shared_sector","individual_candidate"),"official_source_status":enum("shared_sector_initial","individual_initial","individual_partial"),"design_fields":st(),"remaining_gap":st(),"original_content_rule":st(),"brand_design_approved":false,"actual_facility_verified":false,"market_available":false,"product_artifact_verified":false})
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:world103:brand-functional-reference:0.1.0","$defs":defs,"oneOf":[ref("ReferenceSource"),ref("BrandRefLink")]}
Path("brand-reference.schema.json").write_text(json.dumps(schema,indent=2,ensure_ascii=False)+"\n")
Draft202012Validator.check_schema(schema);v=Draft202012Validator(schema)
src=json.loads(Path("source-register.json").read_text());links=json.loads(Path("brand-reference-links.json").read_text())
old=json.loads(Path("W78-source.json").read_text());oldidx={r["id"]:r for r in old};w102=json.loads(Path("/tmp/livs-w102-root/brand-reference-register.json").read_text());w102idx={r["org_id"]:r for r in w102}
sourceidx={r["source_id"]:r for r in src}; checks=[]
def ck(label,actual):checks.append({"name":label,"passed":bool(actual)})
def linkvalid(r):
    if not v.is_valid(r):return False
    k=r["org_id"];orig=oldidx.get(k)
    if not orig:return False
    if r["W78_source"]["raw_key"]!=k or r["brand_id"]!=orig["brand_id"] or r["country_id"]!=orig["country_id"] or r["sector"]!=orig["sector"] or r["original_product_example"]!=orig["product_example"] or r["original_required"]!=orig["required"]:return False
    if r["W102_proposed_referents"]!=w102idx[k]["reference_targets"]:return False
    if any(x not in sourceidx for x in r["source_ids"]):return False
    if k.startswith("D-"):return r["reference_granularity"]=="shared_sector" and r["official_source_status"]=="shared_sector_initial"
    return r["reference_granularity"]=="individual_candidate" and r["source_ids"]==["F-"+k] and r["official_source_status"] in ("individual_initial","individual_partial")
ck("224 unique W78 ids",len(old)==len(oldidx)==224)
ck("224 unique link ids",len(links)==len({r["org_id"] for r in links})==224)
ck("52 source ids",len(src)==len(sourceidx)==52)
ck("G32 + L20 exactly",set(r["scope_id"] for r in src)=={f"G{i:02}" for i in range(1,33)}|{f"L{i:02}" for i in range(1,21)})
ck("172 shared domestic",len([r for r in links if r["reference_granularity"]=="shared_sector"])==172)
ck("15 distinct domestic sectors",len(set(r["sector"] for r in links if r["reference_granularity"]=="shared_sector"))==15)
for r in src:ck(r["source_id"]+":schema and independent rights",v.is_valid(r) and not r["rights"]["allow_asset_reuse"] and r["source_id"]=="F-"+r["scope_id"])
for r in links:ck(r["org_id"]+":link schema+source keys",linkvalid(r))
dom=next(r for r in links if r["org_id"].startswith("D-"));intl=next(r for r in links if r["org_id"]=="G01")
def bad(label,base,fn,f):r=copy.deepcopy(base);fn(r);ck(label,not f(r))
bad("reject unknown source",intl,lambda r:r.update(source_ids=["F-G99"]),linkvalid)
bad("reject individual study claim for D",dom,lambda r:r.update(reference_granularity="individual_candidate"),linkvalid)
bad("reject formal approval",intl,lambda r:r.update(brand_design_approved=True),linkvalid)
bad("reject market availability",intl,lambda r:r.update(market_available=True),linkvalid)
bad("reject artifact approval",intl,lambda r:r.update(product_artifact_verified=True),linkvalid)
bad("reject identity drift",intl,lambda r:r.update(country_id="N99"),linkvalid)
bad("reject unsupported license right",src[0],lambda r:r["rights"].update(allow_asset_reuse=True),v.is_valid)
bad("reject source title masquerade as fact",src[0],lambda r:r.update(observed_fact=""),v.is_valid)
report={"scope":"shape, ID link, rights & evidence state, sector coverage; not source product completeness or game artifact validation","count":len(checks),"passed":sum(x["passed"] for x in checks),"failed":sum(not x["passed"] for x in checks),"source_count":len(src),"link_status_counts":dict(Counter(r["official_source_status"] for r in links)),"checks":checks}
Path("validation-results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
print({k:v for k,v in report.items() if k!="checks"})
assert report["failed"]==0
