"""Independently replay real D trace in the exact compiled C API.
Frozen policy is queried on same observations without pretending its counterfactual moves executed.
"""
import argparse,json,pathlib
from verify_live import API,sha,jwrite
HERE=pathlib.Path(__file__).resolve().parent
def man(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def audit(trace,state,lib,mode=1):
 raw=trace.read_bytes();rows=[json.loads(x) for x in raw.splitlines() if x];a=API(lib);s=a.state(mode)
 tests=0;fails=[];details=[]
 previous=None;lastmodel=sha(s.save());blocked=0;successful=0;different=0;seen=set()
 def ck(ok,label,t):
    nonlocal tests
    tests+=1
    if not ok:fails.append([t,label])
 for row in rows:
    e=row.get("ai")
    if not e:
        previous=row["player"];continue
    tick=e["tick"];cur=row["player"]
    if previous is None:raise ValueError("trace lacks prior pose")
    d=tuple(e["direction"]);target=e["target"];mask=e["mask"];comm=e["committed"];progress=e["progress_mm"]
    ck(tick not in seen,"unique decision tick",tick);seen.add(tick)
    ck(row["tick"]==tick+1==row["physics_tick"],"same authoritative/physics step",tick)
    ck(sha(s.save())==e["model_before"]==lastmodel,"before model sha",tick)
    rc,proposal=s.decide(tick,*previous,*target,mask)
    ck(rc==0 and proposal==d,"independent decision equals D",tick)
    ck(progress==man(previous,target)-man(cur,target),"independent actual progress",tick)
    ck(comm==int(d==(0,0) or previous!=cur),"actual displacement commitment",tick)
    ck(man(previous,cur)<=50,"actual step within 50mm",tick)
    ck(s.feedback(tick,d,comm,progress)==0,"independent actual feedback",tick)
    after=sha(s.save());ck(after==e["model_after"],"after model sha",tick);lastmodel=after
    blocked+=1-comm;successful+=comm
    frozen=a.state(0);frc,fp=frozen.decide(tick,*previous,*target,mask);frozen.close()
    ck(frc==0,"frozen counterfactual proposal",tick)
    diff=(fp!=d);different+=diff
    if diff:details.append({'tick':tick,'position_before':previous,'native_direction':list(d),'frozen_counterfactual_direction':list(fp),'actual_committed':comm,'actual_progress_mm':progress,'mask':mask})
    previous=cur
 ck(s.save()==state.read_bytes(),"native model final checkpoint bytes",-1)
 ck(rows[-1]["decision_count"]==rows[-1]["feedback_count"]==len(seen),"final decision/feedback counters",-1)
 ck(rows[-1]["ai_success"]==successful and rows[-1]["ai_blocked"]==blocked,"final success/block counters",-1)
 return {'scope':('real W142 candidate D trace observations, actual committed outcomes and C API re-execution; frozen policy direction-only counterfactual, no frozen physical execution claim' if mode else 'real W142 frozen-mode D physical execution trace; C API replay with learning disabled'),'trace_sha256':sha(raw),'final_native_ai_sha256':sha(state.read_bytes()),'decisions':len(seen),'actual_committed':successful,'actual_blocked':blocked,'actual_end_player':rows[-1]['player'],'alternative_frozen_direction_count':different,'alternative_frozen_direction_details':details,'checks':tests,'failures':fails}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--trace",type=pathlib.Path,required=True);ap.add_argument("--state",type=pathlib.Path,required=True);ap.add_argument("--lib",type=pathlib.Path,default=HERE/'liblivs_ai.so');ap.add_argument("--out",type=pathlib.Path,required=True);ap.add_argument("--mode",type=int,choices=(0,1),default=1);p=ap.parse_args()
 d=audit(p.trace,p.state,p.lib,p.mode);jwrite(p.out,d)
 print(json.dumps({k:v for k,v in d.items() if k!='alternative_frozen_direction_details'},ensure_ascii=False))
 raise SystemExit(bool(d['failures']))
