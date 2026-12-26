import json, numpy as np, runpy, hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
m=runpy.run_path(str(P/"impact-audit.py"))
a=m["audit"];A=m["A"];L=m["L"];O=m["O"];W=m["W"]
checks=[]
def ck(k,v):checks.append({"name":k,"passed":bool(v)})
noop=a(np.array([],dtype='int64'),np.array([],dtype=bool),label="synthetic_noop")
ck("no-op no physical or route impact",noop["land_removed_cells"]==noop["land_added_cells"]==0 and not noop["affected_routes"])
r=m["roads"][0];site=m["T"][r["from_hub"]]["cell"]
removed=a(np.array([site]),np.array([False]),label="synthetic_test_old_hub_removal")
ck("removed hub detected",any(h["hub_id"]==r["from_hub"] and "land_removed" in h["impact"] for h in removed["hubs"]))
ck("removed land population retained as diagnostic",removed["removed_W105_population"]==int(m["newpop"].ravel()[site]))
ck("road invalid medium detected",any(x["route_id"]==r["id"] and x["invalid_old_medium_visits"]>=1 for x in removed["affected_routes"]))
s=m["seas"][0];cell=int(m["paths"][s["id"]][0][1][3])
added=a(np.array([cell]),np.array([True]),label="synthetic_test_sea_cell")
ck("sea invalid when new land",any(x["route_id"]==s["id"] and x["invalid_old_medium_visits"]>=1 for x in added["affected_routes"]))
ck("new land never automatically assigned",added["unassigned_new_land_cells"]==1)
x=int(A.ravel()[site]);new=1 if x!=1 else 2
reanchor=a(np.array([site]),np.array([True]),np.array([new]),label="synthetic_test_reanchor")
ck("existing cell owner change separate from coast",reanchor["land_added_cells"]==0 and reanchor["existing_land_reanchor_cells"]==1)
ck("same land jurisdiction route dirty",any("jurisdiction_sequence_changed" in x["impact"] for x in reanchor["affected_routes"]))
pending=a(np.array([cell]),np.array([True]),np.array([175]),label="synthetic_test_pending")
ck("pending token no new sovereign ID",pending["pending_bucket_new_land_cells"]==pending["unassigned_new_land_cells"]==1 and not any(x.startswith("PENDING") for x in pending["affected_country_design_review"]))
def r(name):return json.loads((P/name).read_text())
global_=r("global-combined-impact-patch-impact.json");final=r("final-territorial-allocation-candidate-impact.json")
ck("global exact land added",global_["land_added_cells"]==31755 and global_["land_removed_cells"]==0)
ck("global exact ocean-only change",global_["ocean_only_changed_cells"]==2)
ck("no removed urban or rural population",global_["removed_W105_population"]==global_["removed_W72_population"]==0)
ck("all three retained hub positions adjacent only",len(global_["hubs"])==3 and all(h["impact"]==["adjacent_changed_cell"] for h in global_["hubs"]))
ck("22 sea routes direct invalidity",len(global_["affected_routes"])==22 and all(x["mode"]=="sea" and x["invalid_old_medium_visits"]>0 for x in global_["affected_routes"]))
ck("22 sea direct invalidity same territory variant",{x["route_id"] for x in global_["affected_routes"]}=={x["route_id"] for x in final["affected_routes"]})
ck("mapped 27,015 plus pending 4,740",final["land_added_cells"]-final["pending_bucket_new_land_cells"]==27015 and final["pending_bucket_new_land_cells"]==4740)
ck("old country IDs preserved",final["existing_land_reanchor_cells"]==final["removed_cells_with_retained_owner_label"]==0)
ck("territory preview not adoption",final["status"]=="candidate impact only; no migration or adoption")
ck("all required baseline exact comparisons",global_["baseline_route_replay_checks"]==4044 and final["baseline_route_replay_checks"]==4044)
report={"scope":"fixed source replay + candidate diagnostics + synthetic negative/positive tests, not global climate or actual transportation", "baseline_route_checks":m["route_orig_checks"],"check_count":len(checks),"passed":sum(x["passed"] for x in checks),"failed":sum(not x["passed"] for x in checks),"checks":checks}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report['final_input_hashes']={str(p):sha(p) for p in ["/tmp/livs-w106-global/combined-impact-patch.npz","/tmp/livs-w106-ledger/final/territorial-allocation-candidate.npz","/tmp/livs-w106-source/W105-population.npz","/tmp/livs-w106-source/W105-hubs.json","/tmp/livs-w106-source/effective-physical.npz"]}
(P/"validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print({k:v for k,v in report.items() if k!="checks"})
assert report["failed"]==0
