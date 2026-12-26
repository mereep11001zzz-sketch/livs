"""Generate design-only interchange schema. No runtime or production state."""
import json
from pathlib import Path
def ref(k): return {"$ref":"#/$defs/"+k}
def string(**kw): return {"type":"string", **kw}
def integer(**kw): return {"type":"integer", **kw}
def en(*values): return {"enum":list(values)}
def arr(item,**kw): return {"type":"array","items":item,**kw}
def obj(props,optional=()):
    return {"type":"object","properties":props,"required":[k for k in props if k not in optional],"additionalProperties":False}
def nullable(s): return {"anyOf":[s,{"type":"null"}]}
D={}
D["Version"]=string(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
D["Counter"]=string(pattern=r"^(0|[1-9][0-9]*)$")
D["SignedInt"]=string(pattern=r"^(0|-?[1-9][0-9]*)$")
D["ID"]=string(pattern=r"^[a-z][a-z0-9_-]*:[A-Za-z0-9_-]+$")
D["LiveID"]=string(pattern=r"^(?!design:|candidate:|zone:)[a-z][a-z0-9_-]*:[A-Za-z0-9_-]+$")
D["Hash"]=string(pattern=r"^[a-f0-9]{64}$")
D["GitHash"]=string(pattern=r"^[a-f0-9]{40}$")
D["TimeRef"]=obj({"world_time_us":ref("Counter"),"world_min":ref("Counter"),"tick_id":ref("Counter")})
D["Coordinates"]=obj({"x_m":{"type":"number"},"y_m":{"type":"number"},"z_m":{"type":"number"}})
D["WorldContext"]=obj({"world_id":string(pattern="^world:"),"branch_id":string(pattern="^branch:"),"schema_version":ref("Version")})
D["LiveRef"]=obj({"context":ref("WorldContext"),"id":ref("LiveID"),"revision":ref("Counter")})
D["PayloadRef"]=obj({"contract":string(minLength=1),"record_id":ref("LiveID"),"version":ref("Version"),"revision":ref("Counter")})
D["DesignRef"]=obj({"commit":ref("GitHash"),"path":string(minLength=1),"raw_key":string(minLength=1),"catalog_version":ref("Version"),"status":en("candidate","provisional","verified_design","unknown"),"blob_sha":nullable(ref("GitHash"))})
D["DesignAggregate"]=obj({"source":ref("DesignRef"),"zone_ref":ref("DesignRef"),"metric":string(minLength=1),"scenario":string(minLength=1),"period":string(minLength=1),"unit":string(minLength=1),"denominator_ref":nullable(ref("DesignRef")),"status":en("estimated","verified_design","unknown"),"value":nullable({"type":"number"}),"unknown_reason":nullable(string(minLength=1)),"derivation_refs":arr(ref("DesignRef"))})
D["DesignMap"]=obj({"source":ref("DesignRef"),"context":ref("WorldContext"),"mapping_version":ref("Version"),"runtime_targets":arr(ref("LiveRef"),uniqueItems=True),"status":en("unmapped","linked"),"generation_receipt_ref":nullable(ref("LiveRef"))})
D["FrameRef"]=obj({"frame_id":ref("LiveID"),"version":ref("Version"),"orientation":en("production_xyz","region_enu","EX01_eun","gltf"),"parent_frame":nullable(ref("LiveRef")),"origin":obj({"latitude_rad":{"type":"number","minimum":-1.5707963267948966,"maximum":1.5707963267948966},"longitude_rad":{"type":"number","minimum":-3.141592653589793,"exclusiveMaximum":3.141592653589793},"height_m":{"type":"number"},"planet_model":ref("Version")}),"basis_row_major":arr({"type":"number"},minItems=9,maxItems=9)},("origin",))
D["Location"]=obj({"frame":ref("FrameRef"),"position":ref("Coordinates")})
D["EntityState"]=obj({"self":ref("LiveRef"),"entity_kind":en("individual","object","lot","organization","place","resource","account","design","right"),"authority_region":ref("LiveID"),"authority_epoch":ref("Counter"),"lod":en("aggregate","simplified","detailed"),"location":nullable(ref("Location")),"payload_ref":ref("PayloadRef"),"provenance":arr(ref("DesignRef"))})
D["FactRef"]=obj({"fact":ref("LiveRef"),"subject":ref("LiveRef"),"effective_from":ref("TimeRef"),"announced_at":nullable(ref("TimeRef")),"scope_ref":nullable(ref("LiveRef"))})
D["KnowledgeRef"]=obj({"observer":ref("LiveRef"),"observation_ref":ref("PayloadRef"),"belief_ref":ref("PayloadRef"),"source_fact":nullable(ref("FactRef")),"observed_at":ref("TimeRef"),"received_at":nullable(ref("TimeRef")),"confidence":{"type":"number","minimum":0,"maximum":1}})
D["Command"]=obj({"context":ref("WorldContext"),"command_id":ref("LiveID"),"actor_id":ref("LiveID"),"controller_id":ref("LiveID"),"authority_region":ref("LiveID"),"authority_epoch":ref("Counter"),"expected_revisions":arr(ref("LiveRef"),uniqueItems=True),"intent_ref":ref("PayloadRef"),"payload_hash":ref("Hash"),"submitted_at":ref("TimeRef")})
D["Receipt"]=obj({"context":ref("WorldContext"),"command_id":ref("LiveID"),"payload_hash":ref("Hash"),"status":en("pending","committed","rejected","interrupted"),"commit_seq":nullable(ref("Counter")),"outcome_ref":nullable(ref("PayloadRef")),"reason":nullable(string(minLength=1))})
D["Claim"]=obj({"resource":ref("LiveRef"),"kind":en("actor","room","equipment","seat","storage","stock","service"),"start_us":ref("Counter"),"end_us":ref("Counter"),"quantity":{"type":"number","exclusiveMinimum":0},"unit":string(minLength=1),"compatibility_rule":nullable(ref("PayloadRef"))})
D["Reservation"]=obj({"self":ref("LiveRef"),"actor":ref("LiveRef"),"claims":arr(ref("Claim"),minItems=1),"service_ref":ref("PayloadRef"),"status":en("held","prepared","dispatched","arrived","executing","committed","cancelled","failed","interrupted"),"command_id":ref("LiveID"),"expires_at":nullable(ref("TimeRef"))})
D["Inventory"]=obj({"self":ref("LiveRef"),"location":ref("LiveRef"),"item_design":ref("LiveRef"),"lot":nullable(ref("LiveRef")),"serials":arr(ref("LiveID"),uniqueItems=True),"unit":en("item","kg","L","m","kWh","J"),"on_hand":{"type":"number","minimum":0},"reserved":{"type":"number","minimum":0},"stage":en("stored","transit","received")})
D["PostingLine"]=obj({"account":ref("LiveRef"),"domain":en("money","mass","energy","item"),"unit":string(minLength=1),"signed_minor":nullable(ref("SignedInt")),"signed_si":nullable({"type":"number"})})
D["LedgerPosting"]=obj({"self":ref("LiveRef"),"command_id":ref("LiveID"),"lines":arr(ref("PostingLine"),minItems=2),"rule_ref":nullable(ref("PayloadRef"))})
D["Rights"]=obj({"self":ref("LiveRef"),"asset":ref("LiveRef"),"holder":ref("LiveRef"),"kind":en("ownership","share","use","lease","access","custody","license"),"effective_from":ref("TimeRef"),"effective_to":nullable(ref("TimeRef")),"authority_ref":ref("PayloadRef")})
D["Delta"]=obj({"id":ref("LiveID"),"before_revision":ref("Counter"),"after_revision":ref("Counter"),"content_hash":ref("Hash")})
D["CommitEvent"]=obj({"context":ref("WorldContext"),"commit_seq":ref("Counter"),"command_id":ref("LiveID"),"time":ref("TimeRef"),"deltas":arr(ref("Delta")),"causes":arr(ref("LiveID")),"receipt_ref":ref("LiveID"),"posting_refs":arr(ref("LiveRef")),"rule_bundle_hash":ref("Hash")})
D["Transfer"]=obj({"self":ref("LiveRef"),"entity":ref("LiveRef"),"source_region":ref("LiveID"),"destination_region":ref("LiveID"),"old_epoch":ref("Counter"),"next_epoch":ref("Counter"),"status":en("prepared","committed","aborted"),"commit_seq":nullable(ref("Counter"))})
D["Snapshot"]=obj({"context":ref("WorldContext"),"commit_seq":ref("Counter"),"time":ref("TimeRef"),"data_bundle_hash":ref("Hash"),"rule_bundle_hash":ref("Hash"),"state_hash":ref("Hash"),"receipt_hash":ref("Hash")})
D["Migration"]=obj({"context":ref("WorldContext"),"from_version":ref("Version"),"to_version":ref("Version"),"rule_hash":ref("Hash"),"input_hash":ref("Hash"),"output_hash":ref("Hash"),"old_snapshot_ref":ref("LiveID"),"result":en("passed","failed","pending")})
D["Branch"]=obj({"context":ref("WorldContext"),"parent_branch":nullable(string(pattern="^branch:")),"fork_seq":nullable(ref("Counter")),"fork_hash":nullable(ref("Hash"))})
D["BioClock"]=obj({"individual":ref("LiveRef"),"bio_time_us":ref("Counter"),"action_seconds":{"type":"number","minimum":0},"rate_rule":ref("PayloadRef")})
names=["DesignRef","DesignAggregate","DesignMap","EntityState","Command","Receipt","Reservation","Inventory","LedgerPosting","Rights","FactRef","KnowledgeRef","CommitEvent","Transfer","Snapshot","Migration","Branch","BioClock"]
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:world101:contract:0.1.0","title":"WORLD101-D design candidate","$defs":D,"oneOf":[obj({"record_type":{"const":n},"record":ref(n)}) for n in names]}
Path("world-contract.schema.json").write_text(json.dumps(schema,indent=2,ensure_ascii=False)+"\n")
