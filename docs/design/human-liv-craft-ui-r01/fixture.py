"""Pure design contract fixture. Artificial amounts, no cosmetic chemistry, physical garment, game inventory or server."""
import copy,json,hashlib
from pathlib import Path
W={"id":"world-A","rev":1,"inventory":{"cloth":4,"color_material":2},"equipment":["sew","groom"],"skills":{"sew":2,"groom":1},"products":{},"event_ids":[]}
D={"id":"D01","rev":2,"type":"garment","panels":[{"id":"front-L","seam":520},{"id":"back-L","seam":520}],
   "material":"cloth","required_units":2,"equipment":"sew","skill":2,"shape":"shirt","details":{"collar":"stand","pocket":1}}
HAIR={"id":"H01","rev":3,"natural_color":"dark","natural_curl":"wavy","regions":{"front":[{"length":20,"color":"natural"},{"length":80,"color":"treated"}],"side-L":[{"length":70,"color":"natural"}]},"short_state":"dry"}
def prepare_design(d):
 return {"design_id":d["id"],"design_rev":d["rev"],"seam_match":len(d["panels"])==2 and all(x["seam"]>0 for x in d["panels"]) and d["panels"][0]["seam"]==d["panels"][1]["seam"] and d["required_units"]>0 and d["skill"]>=0,"material":d["material"],"needs":d["required_units"],"equipment":d["equipment"],"skill":d["skill"],"preview_only":True}
def hash_state(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def build_product(world,d,preview,event,expected_revision):
 if event in world["event_ids"]:return {"status":"duplicate"}
 if expected_revision!=world["rev"] or d["rev"]!=preview["design_rev"] or d["id"]!=preview["design_id"] or prepare_design(d)!=preview:return {"status":"stale"}
 if not preview["seam_match"]:return {"status":"invalid_structure"}
 if world["inventory"].get(d["material"],0)<d["required_units"]:return {"status":"material"}
 if d["equipment"] not in world["equipment"]:return {"status":"equipment"}
 if world["skills"].get(d["equipment"],0)<d["skill"]:return {"status":"skill"}
 pid=world["id"]+":"+event
 world["inventory"][d["material"]]-=d["required_units"]
 world["products"][pid]={"id":pid,"design_id":d["id"],"design_rev":d["rev"],"world":world["id"],"condition":{"dirt":0,"wet":0,"wear":0}}
 world["event_ids"].append(event);world["rev"]+=1
 return {"status":"produced","id":pid}
def export_design(d):
 # no actual products, possession, condition, inventory, skills, world state
 return copy.deepcopy({k:d[k] for k in ("id","rev","type","panels","material","required_units","equipment","skill","shape","details")})
def hair_preview(h,region,target_mm,expected_rev):
 if expected_rev!=h["rev"] or region not in h["regions"] or target_mm<0:return None
 current=h["regions"][region]
 length=sum(x["length"] for x in current)
 if target_mm>length:return None
 remain=target_mm;seg=[]
 for x in current:
  n=min(remain,x["length"])
  if n>0:seg.append({**x,"length":n})
  remain-=n
 return {"region":region,"base_rev":expected_rev,"target_mm":target_mm,"segments":seg,"preview_only":True}
def apply_hair(h,p,world,event,expected_world_rev):
 if event in world["event_ids"]:return "duplicate"
 if p is None or p["base_rev"]!=h["rev"] or expected_world_rev!=world["rev"]:return "stale"
 # exact preview contract; action/skill outcome is deliberately only artificial exact cut here.
 if hair_preview(h,p["region"],p["target_mm"],h["rev"])!=p:return "invalid"
 if "groom" not in world["equipment"] or world["skills"].get("groom",0)<1:return "unavailable"
 h["regions"][p["region"]]=copy.deepcopy(p["segments"]);h["rev"]+=1;world["event_ids"].append(event);world["rev"]+=1
 return "applied"
def run():
 out=[]
 def ck(n,b):out.append({"id":n,"pass":bool(b)})
 w=copy.deepcopy(W);d=copy.deepcopy(D)
 p=prepare_design(d)
 ck("CR01_preview_only",p["preview_only"] and world_same(w,W))
 ck("CR02_seam",p["seam_match"])
 bad=copy.deepcopy(d);bad["panels"][0]["seam"]=500;pb=prepare_design(bad);before=hash_state(w)
 ck("CR03_invalid_seam",build_product(w,bad,pb,"bad",1)["status"]=="invalid_structure" and hash_state(w)==before)
 for key,val,expected in [("inventory",{"cloth":1},"material"),("equipment",["groom"],"equipment"),("skills",{"sew":1},"skill")]:
  x=copy.deepcopy(W);x[key]=val;before=hash_state(x);ck("CR_"+expected,build_product(x,d,p,"event",1)["status"]==expected and hash_state(x)==before)
 res=build_product(w,d,p,"craft-1",1);ck("CR07_produced",res["status"]=="produced" and w["inventory"]["cloth"]==2 and res["id"]=="world-A:craft-1")
 before=hash_state(w);ck("CR08_idempotence",build_product(w,d,p,"craft-1",2)["status"]=="duplicate" and hash_state(w)==before)
 ck("CR09_world_stale",build_product(w,d,p,"craft-2",1)["status"]=="stale")
 d2=copy.deepcopy(d);d2["rev"]=3;ck("CR10_recipe_stale",build_product(w,d2,p,"craft-2",2)["status"]=="stale")
 pkg=export_design(d)
 ck("CR11_share_design_only",not any(k in pkg for k in ("products","inventory","world","condition","skills")))
 b=copy.deepcopy(W);b["id"]="world-B";b["inventory"]={"cloth":0}
 ck("CR12_import_needs_material",build_product(b,pkg,prepare_design(pkg),"craft-B",1)["status"]=="material" and not b["products"])
 b["inventory"]["cloth"]=3;res2=build_product(b,pkg,prepare_design(pkg),"craft-B",1)
 ck("CR13_new_product",res2["id"]!=res["id"] and b["products"][res2["id"]]["design_id"]==d["id"] and w["inventory"]["cloth"]==2)
 h=copy.deepcopy(HAIR);hp=hair_preview(h,"front",65,3)
 ck("CR14_hair_draft",hash_state(h)==hash_state(HAIR) and hp["preview_only"])
 ck("CR15_cut_segments",hp["segments"]==[{"length":20,"color":"natural"},{"length":45,"color":"treated"}])
 ck("CR16_no_growth_by_cut",hair_preview(h,"front",110,3) is None)
 ck("CR17_negative",hair_preview(h,"front",-2,3) is None)
 ck("CR18_invalid_region",hair_preview(h,"back",40,3) is None)
 ck("CR19_hair_rev",hair_preview(h,"front",65,2) is None)
 w2=copy.deepcopy(W);w2["equipment"]=["sew"];before=hash_state(h)
 ck("CR20_hair_equipment",apply_hair(h,hp,w2,"cut",1)=="unavailable" and hash_state(h)==before)
 w2=copy.deepcopy(W);ck("CR21_hair_actual",apply_hair(h,hp,w2,"cut",1)=="applied" and sum(x["length"] for x in h["regions"]["front"])==65)
 ck("CR22_other_zone",h["regions"]["side-L"]==HAIR["regions"]["side-L"])
 ck("CR23_natural_traits",h["natural_color"]==HAIR["natural_color"] and h["natural_curl"]==HAIR["natural_curl"])
 ck("CR24_hair_duplicate",apply_hair(h,hp,w2,"cut",2)=="duplicate")
 ck("CR25_hair_stale",apply_hair(h,hp,w2,"cut-2",2)=="stale")
 ck("CR26_roundtrip",json.loads(json.dumps({"w":w,"h":h}))=={"w":w,"h":h})
 bad=copy.deepcopy(d);bad["required_units"]=-2;x=copy.deepcopy(W);before=hash_state(x)
 ck("CR27_negative_resource",build_product(x,bad,prepare_design(bad),"bad-resource",1)["status"]=="invalid_structure" and hash_state(x)==before)
 bad=copy.deepcopy(d);bad["panels"][0]["seam"]=bad["panels"][1]["seam"]=-1
 ck("CR28_negative_seam",not prepare_design(bad)["seam_match"])
 bad=copy.deepcopy(d);bad["inventory"]={"cloth":99};bad["product_id"]="forbidden"
 ck("CR29_export_allowlist",not any(k in export_design(bad) for k in ("inventory","product_id")))
 wrong=copy.deepcopy(p);wrong["needs"]=0;x=copy.deepcopy(W);before=hash_state(x)
 ck("CR30_tampered_preview",build_product(x,d,wrong,"tampered",1)["status"]=="stale" and hash_state(x)==before)
 return {"scope":"artificial design-preview and transaction fixture; no physical, traction, texture, actual treatment, skill variability or runtime tested","checks":out,"passed":sum(x["pass"] for x in out),"total":len(out),"hair_preview":hp,"garment_preview":p,"actual_product":res,"recreated":res2}
def world_same(a,b):return hash_state(a)==hash_state(b)
if __name__=="__main__":
 r=run();assert r["passed"]==r["total"];Path("fixture-result.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n");Path("sample-data.json").write_text(json.dumps({"world":W,"design":D,"hair":HAIR},ensure_ascii=False,indent=2)+"\n");print(r["passed"],r["total"])
