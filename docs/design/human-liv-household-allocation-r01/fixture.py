"""Artificial household allocation fixture. All timings, capacity and costs are hypothetical."""
import itertools, json, pathlib, sys, csv, copy
import numpy as np, scipy
from scipy.optimize import milp, Bounds, LinearConstraint
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs");OUT.mkdir(parents=True,exist_ok=True)
# independent one-slot household activities; slots are 30 game-time min each.
TASKS=[
("breakfast",0,(0,),3,100),
("school_pickup",3,(3,),2,150),
("shopping",0,(1,2),2,30),
("laundry",0,(2,3,4),1,20),
("dinner",1,(4,5),3,100),
("support_visit",2,(5,),2,150)]
# name: skills, available slots, max daily accumulated work points, willing activities
ACTORS={
"A":dict(skills=[0,1,2,3],available=[0,1,2,3,4,5],cap=8,willing=[t[0] for t in TASKS]),
"B":dict(skills=[0,1,3],available=[0,1,2,3,4,5],cap=8,willing=[t[0] for t in TASKS]),
"S":dict(skills=[2,3],available=[3,5],cap=4,willing=["school_pickup","support_visit"])}
WANT={"A":{"breakfast":1,"school_pickup":1,"shopping":3,"laundry":5,"dinner":6,"support_visit":1},"B":{"breakfast":5,"school_pickup":5,"shopping":2,"laundry":1,"dinner":1,"support_visit":5},"S":{"school_pickup":3,"support_visit":3}}
def cfg(name):
 d=copy.deepcopy(ACTORS);budget=0;support_consent=False;locked={}
 if name in ["A_ill","A_ill_support","A_ill_no_consent","A_ill_no_budget"]:d["A"]["cap"]=2
 if name=="B_work":d["B"]["available"]=[0,1,2]
 if name in ["A_ill_support","A_ill_no_budget"]:support_consent=True;budget=8 if name=="A_ill_support" else 0
 if name=="A_ill_no_consent":budget=8
 if name=="both_unavailable":d["A"]["available"]=[];d["B"]["available"]=[]
 if name=="B_declines_dinner":d["B"]["willing"].remove("dinner")
 if name=="midday_change":d["A"]["available"]=[0,3,4,5];d["B"]["available"]=[1,2,3,5];locked={"breakfast":("A",0)}
 return d,budget,support_consent,locked
NAMES=["normal","A_ill","A_ill_support","A_ill_no_consent","A_ill_no_budget","B_work","both_unavailable","B_declines_dinner","midday_change"]
def choices(name):
 d,budget,consent,locked=cfg(name);groups=[]
 for tid,skill,slots,effort,penalty in TASKS:
  opts=[]
  for actor,p in d.items():
   if actor=="S" and not consent:continue
   if skill not in p["skills"] or tid not in p["willing"]:continue
   for slot in slots:
    if slot not in p["available"]:continue
    if tid in locked and (actor,slot)!=locked[tid]:continue
    # support costs in fictional U; score is arbitrary fixture points and not a price.
    money=4 if actor=="S" else 0;cost=10*WANT[actor].get(tid,8)+slot+money
    opts.append(dict(task=tid,actor=actor,slot=slot,effort=effort,money=money,cost=cost))
  if tid not in locked:opts.append(dict(task=tid,actor="-",slot=-1,effort=0,money=0,cost=penalty*10))
  groups.append(opts)
 return groups,d,budget,consent,locked
def feasible(sel,d,budget):
 occupied=set();load={a:0 for a in d};money=0
 for o in sel:
  a=o["actor"];money+=o["money"]
  if a=="-":continue
  if (a,o["slot"]) in occupied:return False
  occupied.add((a,o["slot"]));load[a]+=o["effort"]
 return money<=budget and all(load[a]<=d[a]["cap"] for a in d)
def solve(name):
 groups,d,budget,consent,locked=choices(name);flat=sum(groups,[]);n=len(flat);A=[];lo=[];hi=[]
 def add(predicate,coef,l,u):
  A.append([coef(o) if predicate(o) else 0 for o in flat]);lo.append(l);hi.append(u)
 for tid,*_ in TASKS:add(lambda o:o["task"]==tid,lambda o:1,1,1)
 for a,p in d.items():
  add(lambda o:o["actor"]==a,lambda o:o["effort"],0,p["cap"])
  for s in range(6):add(lambda o:o["actor"]==a and o["slot"]==s,lambda o:1,0,1)
 add(lambda o:True,lambda o:o["money"],0,budget)
 # Minimize artificial cost; separate enumeration verifies the optimum. Ties may differ.
 costs=np.array([o["cost"] for o in flat],dtype=float)
 result=milp(costs,integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),constraints=LinearConstraint(np.array(A),np.array(lo),np.array(hi)),options={"mip_rel_gap":0.0})
 if not result.success:raise RuntimeError(result.message)
 selected=[o for o,x in zip(flat,result.x) if x>.5]; score=sum(o["cost"] for o in selected)
 # Independent full enumeration over all options. Not a production scaling approach.
 best=10**9;count=valid=0
 for combo in itertools.product(*groups):
  count+=1
  if feasible(combo,d,budget):
   valid+=1;best=min(best,sum(o["cost"] for o in combo))
 return selected,dict(scenario=name,score=score,oracle_best=best,enumerated=count,feasible_count=valid,unmet=sum(o["actor"]=="-" for o in selected),support=sum(o["actor"]=="S" for o in selected),spent=sum(o["money"] for o in selected),A_work=sum(o["effort"] for o in selected if o["actor"]=="A"),B_work=sum(o["effort"] for o in selected if o["actor"]=="B"),S_work=sum(o["effort"] for o in selected if o["actor"]=="S"),feasible=feasible(selected,d,budget))
def accept(plan,active_rev,signatures,completed):
 # Proposal validation; no mutation of world until accepted.
 if plan["base_rev"]!=active_rev:return "stale"
 required={"A","B"}|{a for a,_ in plan["assignments"].values() if a=="S"}
 if not required.issubset(signatures):return "await_consent"
 if any(plan["assignments"].get(t)!=v for t,v in completed.items()):return "completed_locked"
 return "accepted"
def main():
 allrows=[];summary=[];checks=[];plans={}
 def check(name,cond):checks.append(dict(test=name,passed=bool(cond)))
 for name in NAMES:
  sel,s=solve(name);plans[name]={o["task"]:(o["actor"],o["slot"]) for o in sel}
  summary.append(s);allrows.extend(dict(scenario=name,**o) for o in sel)
  check(name+" optimal equals independent enumeration",s["score"]==s["oracle_best"])
  check(name+" all caps and no overlap",s["feasible"] and len(sel)==len(TASKS))
 si={s["scenario"]:s for s in summary}
 check("normal all covered",si["normal"]["unmet"]==0)
 check("illness cannot force A overload",si["A_ill"]["A_work"]<=2)
 check("funded consenting support reduces unmet",si["A_ill_support"]["unmet"]<si["A_ill"]["unmet"])
 check("support not forced without consent",si["A_ill_no_consent"]["support"]==0)
 check("support not booked without budget",si["A_ill_no_budget"]["support"]==0)
 check("B schedule respected",all(s<=2 for a,s in plans["B_work"].values() if a=="B"))
 check("both unavailable reports unmet",si["both_unavailable"]["unmet"]==6)
 check("decline stops new assignment",plans["B_declines_dinner"]["dinner"][0]!="B")
 check("completed task fixed",plans["midday_change"]["breakfast"]==("A",0))
 check("midday future assignment changes",plans["midday_change"]["dinner"]!=plans["normal"]["dinner"])
 p=dict(base_rev=3,required=["A","B"],assignments=plans["midday_change"])
 check("partial consent not active",accept(p,3,{"A"},{"breakfast":("A",0)})=="await_consent")
 check("both consent accepted",accept(p,3,{"A","B"},{"breakfast":("A",0)})=="accepted")
 check("stale proposal refused",accept(p,4,{"A","B"},{"breakfast":("A",0)})=="stale")
 check("completed task changed refused",accept(p,3,{"A","B"},{"breakfast":("B",0)})=="completed_locked")
 check("solver does not mutate confirmed plan",p["base_rev"]==3 and p["assignments"]==plans["midday_change"])
 sp=dict(base_rev=3,required=[],assignments=plans["A_ill_support"])
 check("support signature cannot be forged by empty required list",accept(sp,3,{"A","B"},{})=="await_consent")
 check("support signature accepts proposal",accept(sp,3,{"A","B","S"},{})=="accepted")
 def write(file,rows):
  with open(OUT/file,"w",newline="") as f:w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
 write("summary.csv",summary);write("assignments.csv",allrows);write("checks.csv",checks)
 (OUT/"inputs.json").write_text(json.dumps(dict(tasks=TASKS,actors=ACTORS,preferences=WANT,scenarios={n:cfg(n) for n in NAMES},numpy=np.__version__,scipy=scipy.__version__),indent=2))
 print(sum(c["passed"] for c in checks),"/",len(checks));print([c for c in checks if not c["passed"]]);print(*summary,sep="\n")
if __name__=="__main__":main()
