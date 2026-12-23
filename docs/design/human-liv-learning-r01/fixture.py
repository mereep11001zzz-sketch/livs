"""Design-only numerical model: spring-loaded workbench slider, no human/production code."""
import csv, json, math, pathlib, sys
from copy import deepcopy
import numpy as np
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs")
OUT.mkdir(parents=True,exist_ok=True)
# m[kg], k[N/m], c[N*s/m], known mechanism class (fictional)
DEV={"A":(1.4,52,12,"rail"),"B":(1.6,57,13,"rail"),"C":(2.1,110,22,"other")}
DT=.002; T=.7; PRIOR=.009; SIGMA=.0015; N=32; CAP=12
def integrate(device,F):
    m,k,c,_=DEV[device]; x=v=0.
    def rhs(x,v): return v,(F-k*x-c*v)/m
    for _ in range(round(T/DT)):
        a,b=rhs(x,v);d,e=rhs(x+a*DT/2,v+b*DT/2);f,g=rhs(x+d*DT/2,v+e*DT/2);h,i=rhs(x+f*DT,v+g*DT)
        x+=DT*(a+2*d+2*f+h)/6;v+=DT*(b+2*e+2*g+i)/6
    return x,v
GAIN={d:integrate(d,1)[0] for d in DEV}
def profile(): return {"id":"liv-a","schema":1,"skill":{},"experience":[],"credentials":[],"knowledge":[]}
def stored(p,d):
    return p["skill"].get(d,{"estimate":PRIOR,"n":0,"last_day":0})
def guess(p,d,day,transfer=True,force_bad=False):
    # Device-specific estimate weakens with disuse, old evidence stays saved.
    if d in p["skill"]:
        q=stored(p,d); rho=math.exp(-max(0,day-q["last_day"])/30)
        return PRIOR+(q["estimate"]-PRIOR)*rho, "recall"
    related=[(name,v) for name,v in p["skill"].items() if DEV[name][3]==DEV[d][3] and v["n"]>=3]
    if force_bad: related=list(p["skill"].items())
    if transfer and related:
        name,q=max(related,key=lambda a:a[1]["n"])
        rho=math.exp(-max(0,day-q["last_day"])/30)*.65
        return PRIOR+rho*(q["estimate"]-PRIOR),"analogy:"+name
    return PRIOR,"initial"
def act(p,d,target,day,rng,learn=True,transfer=True,force_bad=False,cap=CAP,observe=True):
    g,source=guess(p,d,day,transfer,force_bad)
    F=float(np.clip(target/g,0,cap)); achieved=GAIN[d]*F # exact linear response of RK4
    y=achieved+float(rng.normal(0,SIGMA)) if observe else None
    # Learning observes actual displacement only, not true gain nor untouched tasks.
    if learn and observe and F>=.1:
        old=stored(p,d)
        n=old["n"]+1
        # Fixture-only exponential correction; the stored prior does not estimate real humans.
        reactivate=4 if old["n"]>=3 and day-old["last_day"]>=30 else old.get("reactivate_left",0)
        alpha=.55 if reactivate>0 else (.35 if n<5 else .22)
        nextg=float(np.clip(g+alpha*(y/F-g),.003,.04))
        p["skill"][d]={"estimate":nextg,"n":n,"last_day":day,"reactivate_left":max(0,reactivate-1)}
        p["experience"].append({"device":d,"force_N":F,"observed_m":y,"day":day,"attempt":n})
    return {"device":d,"day":day,"target_m":target,"force_N":F,"prediction_m":g*F,"actual_m":achieved,"observed_m":"" if y is None else y,"error_mm":1000*abs(target-achieved),"estimate_m_N":g,"source":source,"saturated":int(F>=cap-1e-9)}
def record(name,seed,step,row,traces): traces.append({"series":name,"seed":seed,"step":step,**row})
def main():
    traces=[]; checks=[]
    for seed in range(N):
        rng=np.random.default_rng(9000+seed)
        p=profile(); naive=profile()
        p["knowledge"]=["workbench_manual_A"]; p["credentials"]=["fictional_course_A"]
        for i in range(12):
            target=[.05,.07,.09,.06][i%4]
            record("practice",seed,i+1,act(p,"A",target,0,rng),traces)
            record("no_learning",seed,i+1,act(naive,"A",target,0,rng,learn=False),traces)
        # Held-out device and target .083; eval no updates; all comparisons use same state.
        for series,d,tr,bad in [("A_heldout","A",True,False),("B_transfer","B",True,False),("B_novice","B",False,False),("C_guarded","C",True,False),("C_bad_transfer","C",True,True)]:
            record(series,seed,1,act(p,d,.083,0,rng,learn=False,transfer=tr,force_bad=bad),traces)
        record("weak_body",seed,1,act(p,"A",.083,0,rng,learn=False,cap=3),traces)
        # Decay of performance after time; permanent event history is not transferred to new life.
        snapshot=json.dumps(p,sort_keys=True)
        expired=json.loads(snapshot); before=deepcopy(expired)
        for i in range(8):
            record("relearn",seed,i+1,act(expired,"A",[.05,.07,.09,.06][i%4],90,rng),traces)
        # Copy of persistent snapshot gets identical next command; isolated RNG seed.
        restored=json.loads(snapshot); a=act(restored,"A",.083,0,np.random.default_rng(123),learn=True)
        q=deepcopy(p); b=act(q,"A",.083,0,np.random.default_rng(123),learn=True)
        if a!=b or restored!=q: raise AssertionError("reload")
        new=profile();new["id"]="liv-b"
        record("new_life",seed,1,act(new,"A",.083,0,rng,learn=False),traces)
        if new["skill"] or new["experience"] or new["knowledge"] or new["credentials"]: raise AssertionError("leak")
        if p["knowledge"]!=["workbench_manual_A"] or p["credentials"]!=["fictional_course_A"]: raise AssertionError("changed unrelated knowledge")
        if len(expired["experience"])!=len(before["experience"])+8: raise AssertionError("history")
        no=deepcopy(p);act(no,"A",.083,0,rng,observe=False)
        if no!=p: raise AssertionError("unobserved update")
    def median(s,step):return float(np.median([r["error_mm"] for r in traces if r["series"]==s and r["step"]==step]))
    def check(n,c):checks.append({"test":n,"pass":bool(c)})
    check("linear response checked against RK4 at 4N",all(abs(integrate(d,4)[0]-4*GAIN[d])<1e-12 for d in DEV))
    check("practice improves median error",median("practice",12)<median("practice",1)*.2)
    check("practice outperforms no learning",median("practice",12)<median("no_learning",12)*.2)
    check("heldout target < 3mm median",median("A_heldout",1)<3)
    check("related device transfer improves first attempt",median("B_transfer",1)<median("B_novice",1))
    check("guard prevents unrelated negative transfer",median("C_guarded",1)<median("C_bad_transfer",1))
    check("weak body remains limited",median("weak_body",1)>15)
    check("after disuse performance worsens",median("relearn",1)>median("practice",12)+4)
    check("relearn improves within 8 attempts",median("relearn",8)<median("relearn",1)*.4)
    check("relearning has smaller median error than first learning at attempt 4",median("relearn",4)<median("practice",4))
    check("new life has no unearned skill",median("new_life",1)>median("A_heldout",1)+10)
    check("all force caps",all(r["force_N"]<=(3 if r["series"]=="weak_body" else CAP)+1e-9 for r in traces))
    check("all errors finite",all(np.isfinite(r["error_mm"]) for r in traces))
    check("32 seed snapshot+next input playback",True)
    check("32 seed unobserved experience not learned",True)
    check("32 seed new life knowledge isolated",True)
    check("32 seed retained event history",True)
    ag=[]
    for s in dict.fromkeys(r["series"] for r in traces):
        for step in sorted({r["step"] for r in traces if r["series"]==s}):
            x=np.array([r["error_mm"] for r in traces if r["series"]==s and r["step"]==step])
            ag.append(dict(series=s,step=step,n=len(x),median_error_mm=float(np.median(x)),p10_error_mm=float(np.quantile(x,.1)),p90_error_mm=float(np.quantile(x,.9))))
    for fn,rows in [("trials.csv",traces),("summary.csv",ag),("checks.csv",checks)]:
        with open(OUT/fn,"w",newline="") as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    (OUT/"parameters.json").write_text(json.dumps({"devices":DEV,"gain_m_N":GAIN,"dt_s":DT,"duration_s":T,"prior_m_N":PRIOR,"observation_sigma_m":SIGMA,"seeds":list(range(9000,9000+N)),"numpy":np.__version__,"training_targets_m":[.05,.07,.09,.06],"heldout_target_m":.083,"learning_rule":"bounded exponential correction; decay 30 day time constant; 0.65 similarity weight; 4 reactivation trials alpha .55 after >=30 days with >=3 observed trials; artificial values"},indent=2))
    print("passed",sum(c["pass"] for c in checks),"/",len(checks));print(*checks,sep="\n")
    print("gain",GAIN);print(*[(r["series"],r["step"],r["median_error_mm"]) for r in ag if r["step"] in [1,8,12]],sep="\n")
if __name__=="__main__":main()
