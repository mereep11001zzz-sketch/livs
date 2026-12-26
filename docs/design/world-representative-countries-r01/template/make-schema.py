import json
from pathlib import Path
def s(**kwargs):return {"type":"string",**kwargs}
def e(*v):return {"enum":list(v)}
def a(item,**kw):return {"type":"array","items":item,**kw}
def o(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
def ref(k):return {"$ref":"#/$defs/"+k}
defs={}
defs["Source"]=o({"catalog_key":s(minLength=1),"raw_key":s(minLength=1),"ledger_field":s(minLength=1)})
defs["Claim"]=o({"field":s(minLength=1),"value":{},"status":e("source_candidate","proposal","unknown"),"sources":a(ref("Source")),"rationale":s(minLength=1)})
defs["Section"]=o({"status":e("draft","verified_design","unknown","not_applicable"),"claims":a(ref("Claim"),minItems=1),"required_checks":a(s(minLength=1),minItems=1,uniqueItems=True)})
defs["Unknown"]=o({"field":s(minLength=1),"reason":s(minLength=1),"dependency":s(minLength=1)})
defs["Referent"]=o({"target_content_key":s(minLength=1),"origin":e("existing_W69_motif","new_real_reference_proposal","original_no_analogue","unknown"),"referent_name":{"type":["string","null"]},"reference_url":{"type":["string","null"]},"sources":a(ref("Source")),"borrowed_attributes":a(s(minLength=1)),"fictional_transformation":{"type":["string","null"]},"status":e("source_candidate","proposal","unknown")})
defs["ReferenceCoverage"]=o({"category":e(*"country city geography building_facility_use culture_language institution_education_health mobility_network workplace_industry brands_organization_product_store lifestyle".split()),"entries":a(ref("Referent")),"status":e("draft","verified_design","unknown"),"required_check":s(minLength=1)})
sections="identity geography history culture institutions economy_brands settlements networks_services daily_life cross_border".split()
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:world102:country-detail:0.1.0","title":"WORLD102 draft country detail (not formal adoption)","$defs":defs,**o({"schema_version":{"const":"0.1.0"},"country_id":s(pattern="^(N(0[1-9]|[12][0-9]|30)|P(00[1-9]|0[1-9][0-9]|1[0-3][0-9]|14[0-2]))$"),"source_commit":s(pattern="^[a-f0-9]{40}$"),"source_revision":{"type":"integer","minimum":1},"continent_id":e("C1","C2","C3","C4","C5","C6"),"continent_source":s(minLength=1),"formal_adoption":{"const":False},"record_kind":{"const":"country_detail_design_candidate"},"sections":o({x:ref("Section") for x in sections}),"reference_coverage":a(ref("ReferenceCoverage"),minItems=10,maxItems=10),"unknowns":a(ref("Unknown"),minItems=1),"gate":o({"C0":e("pending_validation","source_linked","passed_design"),"C1":e("pending","passed_design"),"C2":e("pending","passed_design"),"C3":{"const":"not_adopted"},"C4":{"const":"not_generated"},"C5":{"const":"not_tested"}})})}
Path("country-detail.schema.json").write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n')
