"""Synthetic design knowledge/ownership/life-entry fixture. No game or network."""
import copy,json,random
from pathlib import Path
WORLD={"id":"fixture-world","revision":7,"regions":["街","郊外","開拓地"],"homes":["home-a","home-b","home-c"],"active":True}
CANDIDATES=[
 {"id":"L01","name":"ミナ","age":25,"region":"街","activity":"創作","public_history":"街で暮らし、服飾を学んだ","live":True,"controller":None,"reserved":None,"world":"fixture-world","revision":4,"private_memory":"fixture-private-1"},
 {"id":"L02","name":"レオ","age":29,"region":"郊外","activity":"創作","public_history":"郊外で暮らし、木工を学んだ","live":True,"controller":None,"reserved":None,"world":"fixture-world","revision":2,"private_memory":"fixture-private-2"},
 {"id":"L03","name":"サラ","age":34,"region":"街","activity":"交流","public_history":"街で暮らし、地域活動に関わる","live":True,"controller":None,"reserved":None,"world":"fixture-world","revision":5,"private_memory":"fixture-private-3"},
 {"id":"L04","name":"予約済み例","age":25,"region":"街","activity":"創作","public_history":"既存リヴ","live":True,"controller":"player-other","reserved":None,"world":"fixture-world","revision":9,"private_memory":"not-shared"},
 {"id":"L05","name":"別世界例","age":26,"region":"街","activity":"創作","public_history":"他世界","live":True,"controller":None,"reserved":None,"world":"other-world","revision":1},
 {"id":"L06","name":"死亡例","age":90,"region":"街","activity":"創作","public_history":"過去の人生","live":False,"controller":None,"reserved":None,"world":"fixture-world","revision":1}]
PREFS={"region":"街","activity":"創作","age":[20,35]}
PUBLIC=("id","name","age","region","activity","public_history","revision")
def eligible(c,w):
 return c["world"]==w["id"] and c["live"] and c["controller"] is None and c["reserved"] is None
def score(c,p):
 reasons=[]
 for k in ("region","activity"):
  if p.get(k) and c[k]==p[k]:reasons.append(k)
 if p.get("age") and p["age"][0]<=c["age"]<=p["age"][1]:reasons.append("age")
 return len(reasons),reasons
def select(cs,w,p,mode,k=3,seed=5):
 # k=3/weights are only design fixture examples, not agreed gameplay values.
 available=[c for c in cs if eligible(c,w)]
 if mode=="questions":
  available.sort(key=lambda c:(-score(c,p)[0],c["id"]))
 elif mode=="random":
  available.sort(key=lambda c:c["id"]);random.Random(seed).shuffle(available)
 elif mode=="list":available.sort(key=lambda c:c["id"])
 else:raise ValueError(mode)
 return [{**{k:c[k] for k in PUBLIC},"matching":score(c,p)[1] if mode=="questions" else []} for c in available[:k]]
def reserve(state,who,selected,rev):
 c=state[selected]
 if c["revision"]!=rev or not eligible(c,WORLD):return {"status":"unavailable","id":selected}
 c["reserved"]=who;c["revision"]+=1
 return {"status":"reserved","id":selected,"revision":c["revision"]}
def cancel_reservation(state,who,selected,revision):
 c=state[selected]
 if c["reserved"]!=who or c["revision"]!=revision:return False
 c["reserved"]=None;c["revision"]+=1;return True
def commit(state,who,selected,revision):
 c=state[selected]
 if c["reserved"]!=who or c["revision"]!=revision or c["controller"] is not None or not c["live"]:return False
 c["controller"]=who;c["reserved"]=None;c["revision"]+=1;return True
def adjust(record,change,bounds):
 # Accept only a validated body-input field with a defined interval; no exact anthropometric values are adopted.
 if any(k not in bounds or not bounds[k][0]<=v<=bounds[k][1] for k,v in change.items()):return None
 return {**record,"appearance_delta":dict(change)}
def history_valid(h,world):
 if h["age"]<0 or h["region"] not in world["regions"] or h["home"] not in world["homes"]:return False
 if h["id"] in {c["id"] for c in CANDIDATES}:return False
 if any(e["age"]<0 or e["age"]>h["age"] or e["rewrite_existing"] for e in h["events"]):return False
 return h["ownership_valid"] and h["relation_valid"] and len({e["id"] for e in h["events"]})==len(h["events"])
HISTORY={"id":"NEW-01","age":24,"region":"郊外","home":"home-b","ownership_valid":True,"relation_valid":True,
 "events":[{"age":0,"id":"birth","rewrite_existing":False},{"age":17,"id":"school","rewrite_existing":False},{"age":22,"id":"experience","rewrite_existing":False}]}
def handover(old,new,reason,lawful_assets):
 if reason not in ["death","retirement"] or old["id"]==new["id"]:return None
 # This is the sample policy, not final death/retirement eligibility law.
 return {"player_history":list(old["player_history"]),"new_liv_id":new["id"],"new_knowledge":list(new["knowledge"]),"assets_transferred":list(lawful_assets)}
def check():
 out=[]
 def ck(i,b):out.append({"id":i,"pass":bool(b)})
 q=select(CANDIDATES,WORLD,PREFS,"questions");ck("EN01_multiple",len(q)==3)
 ck("EN02_rank_reason",q[0]["id"]=="L01" and len(q[0]["matching"])==3)
 ck("EN03_eligibility",set(x["id"] for x in q)=={"L01","L02","L03"})
 ck("EN04_hidden",all("private_memory" not in c for c in q))
 ck("EN05_no_rewrite",CANDIDATES[0]["controller"] is None and CANDIDATES[0]["revision"]==4)
 ck("EN06_list",len(select(CANDIDATES,WORLD,{},"list"))==3)
 ck("EN07_random",select(CANDIDATES,WORLD,{},"random",seed=13)==select(CANDIDATES,WORLD,{},"random",seed=13))
 ck("EN08_empty",select([CANDIDATES[3]],WORLD,PREFS,"questions")==[])
 st={c["id"]:copy.deepcopy(c) for c in CANDIDATES}
 a=reserve(st,"player-a","L01",4);b=reserve(st,"player-b","L01",4)
 ck("EN09_reservation",a["status"]=="reserved" and b["status"]=="unavailable")
 ck("EN10_stale",not commit(st,"player-a","L01",4))
 ck("EN11_control",commit(st,"player-a","L01",5) and st["L01"]["controller"]=="player-a")
 ck("EN12_other",not commit(st,"player-b","L01",6))
 base={"id":"L01","history":["event-z"],"knowledge":["own"],"body_revision":4}
 ck("EN13_bounds_unknown",adjust(base,{"height":.01},{}) is None)
 adj=adjust(base,{"fixture_slider":.1},{"fixture_slider":(-.2,.2)})
 ck("EN14_identity",adj["id"]==base["id"] and adj["history"]==base["history"] and adj["knowledge"]==base["knowledge"])
 ck("EN15_out_of_bound",adjust(base,{"fixture_slider":.3},{"fixture_slider":(-.2,.2)}) is None)
 ck("EN16_new_history",history_valid(HISTORY,WORLD))
 h=copy.deepcopy(HISTORY);h["events"][1]["age"]=30;ck("EN17_future_event",not history_valid(h,WORLD))
 h=copy.deepcopy(HISTORY);h["events"][0]["rewrite_existing"]=True;ck("EN18_no_rewrite",not history_valid(h,WORLD))
 h=copy.deepcopy(HISTORY);h["home"]="nonexistent";ck("EN19_home",not history_valid(h,WORLD))
 h=copy.deepcopy(HISTORY);h["ownership_valid"]=False;ck("EN20_ownership",not history_valid(h,WORLD))
 h=copy.deepcopy(HISTORY);h["relation_valid"]=False;ck("EN21_relation",not history_valid(h,WORLD))
 old={"id":"old","player_history":["past"],"knowledge":["old-only"]};new={"id":"new","knowledge":["new-only"]}
 ck("EN22_no_freetoggle",handover(old,new,"arbitrary",[]) is None)
 t=handover(old,new,"retirement",["lawful-asset"])
 ck("EN23_transfer",t["new_knowledge"]==["new-only"] and t["player_history"]==["past"] and t["assets_transferred"]==["lawful-asset"])
 ck("EN24_roundtrip",json.loads(json.dumps(st))==st)
 st2={c["id"]:copy.deepcopy(c) for c in CANDIDATES}
 r=reserve(st2,"player-a","L02",2);snapshot=copy.deepcopy(st2)
 ck("EN25_reject_preserves",reserve(st2,"player-b","L02",2)["status"]=="unavailable" and st2==snapshot)
 ck("EN26_only_owner_cancel",not cancel_reservation(st2,"player-b","L02",r["revision"]))
 ck("EN27_release",cancel_reservation(st2,"player-a","L02",r["revision"]) and eligible(st2["L02"],WORLD))
 ck("EN28_resume_reservation",not commit(st2,"player-a","L02",r["revision"]))
 return {"scope":"artificial review fixture; question scoring, reservation and bounds are illustrative; no game/server/physical data", "preview":q,"checks":out,"passed":sum(x["pass"] for x in out),"total":len(out)}
if __name__=="__main__":
 r=check();assert r["passed"]==r["total"];Path("fixture-result.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
 Path("sample-data.json").write_text(json.dumps({"world":WORLD,"candidates":CANDIDATES,"prefs":PREFS,"new_history":HISTORY},ensure_ascii=False,indent=2)+"\n")
 print(r["passed"],r["total"])
