"""Synthetic design acceptance examples; NOT a production engine, storage or simulator."""
import copy, hashlib, json, math
from collections import defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator
schema=json.loads(Path("world-contract.schema.json").read_text())
Draft202012Validator.check_schema(schema)
validator=Draft202012Validator(schema)
ctx={"world_id":"world:synthetic","branch_id":"branch:main","schema_version":"0.1.0"}
def live(id,rev="0",context=ctx):return {"context":context,"id":id,"revision":rev}
def t(us): return {"world_time_us":str(us),"world_min":str(us//60000000),"tick_id":"0"}
def payload(id="intent:x"):return {"contract":"existing:action","record_id":id,"version":"1.0.0","revision":"0"}
def dh(s): return hashlib.sha256(json.dumps(s,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def record(typ,r):return {"record_type":typ,"record":r}
src={"commit":"72b30f8fbf833685b3a2dd630f00b53fa539b0ac","path":"synthetic-example-not-source.csv","raw_key":"U-N01-U01","catalog_version":"0.1.0","status":"candidate","blob_sha":None}
agg={"source":src,"zone_ref":src,"metric":"staff_slots_design","scenario":"synthetic","period":"world year","unit":"role slots","denominator_ref":None,"status":"estimated","value":100,"unknown_reason":None,"derivation_refs":[]}
def design_map(targets,receipt):return {"source":src,"context":ctx,"mapping_version":"0.1.0","runtime_targets":targets,"status":"linked" if targets else "unmapped","generation_receipt_ref":receipt}
actor=live("liv:alice")
def claim(id,kind,start,end,qty=1):return {"resource":live(id),"kind":kind,"start_us":str(start),"end_us":str(end),"quantity":qty,"unit":"slot","compatibility_rule":None}
def reservation(n,start,end,kind):
    return {"self":live("reservation:"+n),"actor":actor,"claims":[claim("liv:alice","actor",start,end),claim("room:"+kind,"room",start,end)],"service_ref":payload("service:"+kind),"status":"held","command_id":"command:"+n,"expires_at":None}
def posting(domain,unit,amounts):
    return {"self":live("posting:x"),"command_id":"command:x","lines":[{"account":live("account:a"+str(i)),"domain":domain,"unit":unit,"signed_minor":str(a) if domain in ("money","item") else None,"signed_si":a if domain in ("mass","energy") else None} for i,a in enumerate(amounts)],"rule_ref":None}
def inventory(on,reserved,stage="stored"):
    return {"self":live("inventory:item"),"location":live("place:shop"),"item_design":live("designbook:x"),"lot":None,"serials":[],"unit":"item","on_hand":on,"reserved":reserved,"stage":stage}
command={"context":ctx,"command_id":"command:x","actor_id":"liv:alice","controller_id":"controller:x","authority_region":"region:source","authority_epoch":"1","expected_revisions":[actor],"intent_ref":payload(),"payload_hash":dh("payload"),"submitted_at":t(0)}
receipt={"context":ctx,"command_id":"command:x","payload_hash":command["payload_hash"],"status":"committed","commit_seq":"1","outcome_ref":payload("outcome:x"),"reason":None}
transfer={"self":live("transfer:x"),"entity":actor,"source_region":"region:source","destination_region":"region:dest","old_epoch":"1","next_epoch":"2","status":"committed","commit_seq":"2"}
fact={"fact":live("fact:x"),"subject":actor,"effective_from":t(100),"announced_at":t(90),"scope_ref":None}
knowledge={"observer":actor,"observation_ref":payload("obs:x"),"belief_ref":payload("belief:x"),"source_fact":fact,"observed_at":t(115),"received_at":t(115),"confidence":0.8}
snapshot={"context":ctx,"commit_seq":"1","time":t(100),"data_bundle_hash":dh("data"),"rule_bundle_hash":dh("rules"),"state_hash":dh({"liv:alice":"1"}),"receipt_hash":dh(receipt)}
event={"context":ctx,"commit_seq":"1","command_id":"command:x","time":t(100),"deltas":[{"id":"liv:alice","before_revision":"0","after_revision":"1","content_hash":dh("state")}],"causes":[],"receipt_ref":"receipt:x","posting_refs":[],"rule_bundle_hash":dh("rules")}
frame={"frame_id":"frame:x","version":"0.1.0","orientation":"production_xyz","parent_frame":None,"basis_row_major":[1,0,0,0,1,0,0,0,1]}
entity={"self":actor,"entity_kind":"individual","authority_region":"region:source","authority_epoch":"1","lod":"aggregate","location":{"frame":frame,"position":{"x_m":0,"y_m":0,"z_m":0}},"payload_ref":payload("individual:x"),"provenance":[]}
rights={"self":live("right:x"),"asset":live("obj:x"),"holder":actor,"kind":"ownership","effective_from":t(0),"effective_to":None,"authority_ref":payload("rule:x")}
migration={"context":ctx,"from_version":"0.1.0","to_version":"0.2.0","rule_hash":dh("migration"),"input_hash":dh("before"),"output_hash":dh("after"),"old_snapshot_ref":"snapshot:x","result":"passed"}
branch={"context":ctx,"parent_branch":None,"fork_seq":None,"fork_hash":None}
bioclock={"individual":actor,"bio_time_us":"0","action_seconds":0.0,"rate_rule":payload("rate:x")}
examples=[record(k,v) for k,v in [
("DesignRef",src),("DesignAggregate",agg),("DesignMap",design_map([],None)),("EntityState",entity),("Command",command),("Receipt",receipt),("Reservation",reservation("medical",100,200,"clinic")),("Inventory",inventory(10,1)),("LedgerPosting",posting("money","currency:RIN",[-500,500])),("Rights",rights),("FactRef",fact),("KnowledgeRef",knowledge),("CommitEvent",event),("Transfer",transfer),("Snapshot",snapshot),("Migration",migration),("Branch",branch),("BioClock",bioclock)]]
# semantic acceptance examples, separate from shape checking
checks=[]
def check(name,actual,expected=True):
    checks.append({"name":name,"passed":bool(actual==expected),"expected":expected})
def shape(x):return validator.is_valid(x)
def m(r,**kw):return {**r,**kw}
def aggregate_valid(r):return (r["value"] is None and bool(r["unknown_reason"])) if r["status"]=="unknown" else r["value"] is not None and r["unknown_reason"] is None
def mapping_valid(r):return (not r["runtime_targets"] and r["generation_receipt_ref"] is None) if r["status"]=="unmapped" else bool(r["runtime_targets"] and r["generation_receipt_ref"] and all(x["context"]==r["context"] for x in r["runtime_targets"]))
def schedule_valid(res):
    by=defaultdict(list)
    for r in res:
        if r["status"] in ("cancelled","failed","interrupted","committed"):continue
        for c in r["claims"]:
            a,b=int(c["start_us"]),int(c["end_us"])
            if a>=b:return False
            if c["kind"] in ("actor","room"):
                by[(c["resource"]["context"]["branch_id"],c["resource"]["id"])].append((a,b,c["quantity"]))
    for slots in by.values():
        for point in {a for a,b,q in slots}:
            if sum(q for a,b,q in slots if a<=point<b)>1:return False
    return True
def ledger_valid(p):
    balances=defaultdict(float); minor=defaultdict(int)
    for line in p["lines"]:
        key=line["domain"],line["unit"]
        if line["domain"] in ("money","item"):
            if line["signed_minor"] is None or line["signed_si"] is not None:return False
            minor[key]+=int(line["signed_minor"])
        else:
            if line["signed_minor"] is not None or line["signed_si"] is None:return False
            balances[key]+=line["signed_si"]
    return all(x==0 for x in minor.values()) and all(abs(x)<=1e-9 for x in balances.values())
def inv_valid(r):return r["on_hand"]>=r["reserved"] and (r["unit"]!="item" or all(float(r[k]).is_integer() for k in ("on_hand","reserved"))) and len(r["serials"])<=r["on_hand"]
def admit(cmd,known,epoch,rev):
    k=cmd["context"]["branch_id"],cmd["command_id"]
    if k in known:return "same_receipt" if known[k]["payload_hash"]==cmd["payload_hash"] else "changed_payload"
    if cmd["authority_epoch"]!=epoch:return "stale_epoch"
    if cmd["expected_revisions"][0]["revision"]!=rev:return "stale_revision"
    return "new"
def time_valid(r):return int(r["world_min"])==int(r["world_time_us"])//60000000
def transfer_valid(r):return r["source_region"]!=r["destination_region"] and int(r["next_epoch"])==int(r["old_epoch"])+1 and (r["commit_seq"] is not None)==(r["status"]=="committed")
def replay(state,events,context):
    state=state.copy()
    for e in events:
        if e["context"]!=context:return None
        for d in e["deltas"]:
            if state.get(d["id"])!=d["before_revision"]:return None
            state[d["id"]]=d["after_revision"]
    return state
def det(a):return a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6])
for x in examples:check("schema:"+x["record_type"],shape(x))
check("unknown aggregate",aggregate_valid(m(agg,status="unknown",value=None,unknown_reason="not recorded")))
check("unknown != zero",aggregate_valid(m(agg,status="unknown",value=0,unknown_reason="not recorded")),False)
check("known zero",aggregate_valid(m(agg,value=0)))
check("mapping unminted",mapping_valid(design_map([],None)))
check("mapping requires generation receipt",mapping_valid(design_map([actor],None)),False)
check("candidate id cannot be live",shape(record("EntityState",m(entity,self=live("candidate:N01")))),False)
check("raw country key cannot be live",shape(record("EntityState",m(entity,self=live("N01")))),False)
check("schema_version separate",shape(record("EntityState",m(entity,self=live("liv:alice","0.1.0")))),False)
a=reservation("education",100,200,"school");b=reservation("medical",199,300,"clinic")
check("cross-sector same actor overlap",schedule_valid([a,b]),False)
check("adjacent booking",schedule_valid([a,reservation("medical",200,300,"clinic")]))
check("cancel releases slot",schedule_valid([a,m(b,status="cancelled")]))
check("illegal interval",schedule_valid([reservation("empty",100,100,"school")]),False)
check("money exact",ledger_valid(posting("money","currency:RIN",[-25,25])))
check("money large exact",ledger_valid(posting("money","currency:RIN",[-9007199254740993,9007199254740992])),False)
check("money unbalanced",ledger_valid(posting("money","currency:RIN",[-25,24])),False)
p=posting("money","currency:RIN",[-25,25]);p["lines"][1]["unit"]="currency:other"
check("cross-currency not netted",ledger_valid(p),False)
check("mass input=output+waste",ledger_valid(posting("mass","kg",[-10,8,2])))
check("energy input=output+heat",ledger_valid(posting("energy","J",[-100,45,55])))
check("inventory reserve valid",inv_valid(inventory(20,20)))
check("negative available",inv_valid(inventory(20,21)),False)
check("fraction of indivisible item",inv_valid(inventory(20.5,2)),False)
check("dispatch separate transit",sum(x["on_hand"] for x in [inventory(7,0),inventory(3,0,"transit"),inventory(0,0,"received")])==10)
known={("branch:main","command:x"):receipt}
check("retry after handoff same receipt",admit(command,known,"2","1"),"same_receipt")
check("retry payload collision",admit(m(command,payload_hash=dh("other")),known,"2","1"),"changed_payload")
check("unseen old epoch",admit(m(command,command_id="command:y"),known,"2","0"),"stale_epoch")
check("stale revision",admit(command,{},"1","1"),"stale_revision")
check("fresh valid command",admit(command,{},"1","0"),"new")
check("handoff commit",transfer_valid(transfer))
check("handoff before commit",transfer_valid(m(transfer,status="prepared",commit_seq=None)))
check("handoff wrong fence",transfer_valid(m(transfer,next_epoch="1")),False)
check("world_min floor",time_valid(t(60000001)))
check("inconsistent time",time_valid(m(t(60000001),world_min="0")),False)
check("fact effective before knowledge",int(fact["effective_from"]["world_time_us"])<int(knowledge["observed_at"]["world_time_us"]))
check("physics rule before announce distinct",int(fact["announced_at"]["world_time_us"])<int(fact["effective_from"]["world_time_us"]))
check("replay snapshot hash",dh(replay({"liv:alice":"0"},[event],ctx))==snapshot["state_hash"])
check("double replay rejected",replay({"liv:alice":"0"},[event,event],ctx) is None)
check("branch mixing rejected",replay({"liv:alice":"0"},[event],m(ctx,branch_id="branch:fork")) is None)
check("LOD same stable ID and revision",entity["self"]==m(entity,lod="detailed")["self"])
check("mm to meter",1000*0.001==1.0)
check("gltf proper rotation",det([-1,0,0,0,0,1,0,1,0])==1)
check("mirror rejected",det([-1,0,0,0,1,0,0,0,1])==1,False)
check("dateline geodesic compact sphere",abs(1250000*math.radians(.2)-4363.323129985824)<1e-6)
check("world clock vs independent biological time",t(60000000)["world_min"]=="1" and bioclock["bio_time_us"]=="0")
Path("synthetic-fixtures.json").write_text(json.dumps(examples,indent=2,ensure_ascii=False)+"\n")
report={"scope":"synthetic schema and selected semantic examples, not production tests","schema_id":schema["$id"],"count":len(checks),"passed":sum(c["passed"] for c in checks),"failed":sum(not c["passed"] for c in checks),"checks":checks}
Path("validation-results.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="checks"}))
assert not report["failed"]
