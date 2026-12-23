"""Design-only nonhuman two-link fixture, original geometry; not an LIVS model."""
import csv, json, math, pathlib, sys, time
import numpy as np
import mujoco as mj
P=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs")
P.mkdir(exist_ok=True,parents=True)
PROFILES={"A":(.32,.24,1.2,.7,12.,6.),"B":(.22,.35,.9,1.0,12.,6.),"C":(.20,.18,.65,.5,12.,6.),"D":(.32,.24,1.2,.7,2.5,1.2)}
TARGETS={"common":(.43,.15),"unseen":(.34,.27),"far":(.72,.10),"pad":(.44,.15)}
QMIN=np.array([-1.8,0.08]); QMAX=np.array([1.65,2.7]); DT=.002
def xml(prof,pad=False):
    a,b,m1,m2,t1,t2=prof
    return f"""<mujoco model="original_two_link_shelf_fixture">
<compiler angle="radian"/><option timestep="{DT}" gravity="0 0 -9.81" integrator="implicitfast"/>
<default><joint damping=".12" armature=".008" limited="true"/><geom friction=".7 .01 .001" condim="3"/></default>
<worldbody>
<geom name="pad" type="box" pos=".48 0 .15" size=".025 .08 .065" contype="{1 if pad else 0}" conaffinity="{1 if pad else 0}"/>
<body name="link1"><joint name="j1" axis="0 -1 0" range="-1.8 1.65"/>
<geom type="capsule" fromto="0 0 0 {a} 0 0" size=".015" mass="{m1}" contype="0" conaffinity="0"/>
<body name="link2" pos="{a} 0 0"><joint name="j2" axis="0 -1 0" range=".08 2.7"/>
<geom type="capsule" fromto="0 0 0 {b} 0 0" size=".013" mass="{m2}" contype="0" conaffinity="0"/>
<geom name="tip" type="sphere" pos="{b} 0 0" size=".025" mass=".04"/>
<site name="endpoint" pos="{b} 0 0" size=".006"/>
</body></body>
</worldbody><actuator>
<motor joint="j1" ctrllimited="true" ctrlrange="-{t1} {t1}"/>
<motor joint="j2" ctrllimited="true" ctrlrange="-{t2} {t2}"/>
</actuator></mujoco>"""
def fk(q,a,b):
    return np.array([a*math.cos(q[0])+b*math.cos(sum(q)),a*math.sin(q[0])+b*math.sin(sum(q))])
def goal(target,prof):
    a,b,*_=prof; x,z=target
    c=(x*x+z*z-a*a-b*b)/(2*a*b)
    if c<-1 or c>1: return None
    q2=math.acos(c); q1=math.atan2(z,x)-math.atan2(b*math.sin(q2),a+b*math.cos(q2))
    q=np.array([q1,q2])
    return q if np.all(q>=QMIN) and np.all(q<=QMAX) else None
def run(pname,tname,mode):
    prof=PROFILES[pname]; target=TARGETS[tname]
    model=mj.MjModel.from_xml_string(xml(prof,tname=="pad"))
    data=mj.MjData(model)
    data.qpos[:]=[-.65,1.8]; mj.mj_forward(model,data)
    start=data.qpos.copy(); q=goal(target,prof)
    if mode=="reuse_A": q=goal(target,PROFILES["A"])
    if q is None or np.any(q<QMIN) or np.any(q>QMAX):
        return {"profile":pname,"task":tname,"mode":mode,"status":"refused_unreachable","end_error_mm":"","max_limit_violation_deg":"","peak_tau_Nm":"","contact_frames":0,"max_contact_N":"","max_penetration_mm":"","steady_error_mm":"","final_speed_rad_s":""},[]
    trace=[]; peak=violation=penetration=contactmax=0.; contacted=0
    for k in range(2000):
        t=k*DT
        # Smooth shared motion intent, not stored animation. Same controller for all.
        u=min(t/.85,1.); s=3*u*u-2*u*u*u; ds=(6*u-6*u*u)/.85 if u<1 else 0.
        ref=start+s*(q-start); vel=ds*(q-start)
        data.ctrl[:]=np.clip(np.array([55.,35.])*(ref-data.qpos)+np.array([5.,3.])*(vel-data.qvel)+data.qfrc_bias,-np.array(prof[-2:]),np.array(prof[-2:]))
        mj.mj_step(model,data); mj.mj_forward(model,data)
        pos=data.site("endpoint").xpos[[0,2]].copy()
        err=float(np.linalg.norm(pos-target))*1000
        peak=max(peak,float(np.max(np.abs(data.ctrl))))
        violation=max(violation,float(np.max(np.maximum(QMIN-data.qpos,data.qpos-QMAX))),0.)
        force=0.; dp=0.
        for i in range(data.ncon):
            f=np.zeros(6); mj.mj_contactForce(model,data,i,f)
            force+=f[0]; dp=max(dp,-float(data.contact[i].dist))
        if force>0.01: contacted+=1
        penetration=max(penetration,dp); contactmax=max(contactmax,force)
        if k%10==0 or k==1999:
            trace.append(dict(profile=pname,task=tname,mode=mode,time_s=round(float(data.time),6),x_m=float(pos[0]),z_m=float(pos[1]),q1_rad=float(data.qpos[0]),q2_rad=float(data.qpos[1]),tau1_Nm=float(data.ctrl[0]),tau2_Nm=float(data.ctrl[1]),err_mm=err,force_N=force,penetration_mm=dp*1000))
    err_mean=float(np.mean([x["err_mm"] for x in trace if x["time_s"]>=3.5]))
    return dict(profile=pname,task=tname,mode=mode,status="simulated",end_error_mm=err,max_limit_violation_deg=math.degrees(violation),peak_tau_Nm=peak,contact_frames=contacted,max_contact_N=contactmax,max_penetration_mm=penetration*1000,steady_error_mm=err_mean,final_speed_rad_s=float(np.linalg.norm(data.qvel))),trace
def savecsv(name,rows):
    with open(P/name,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader(); w.writerows(rows)
def main():
    records=[]; traces=[]
    for p in PROFILES:
        for t in TARGETS:
            st,rows=run(p,t,"adapt");records.append(st); traces+=rows
    st,rows=run("B","common","reuse_A");records.append(st);traces+=rows
    for p,v in PROFILES.items(): (P/f"{p}.xml").write_text(xml(v),encoding="utf-8")
    (P/"A-pad.xml").write_text(xml(PROFILES["A"],True),encoding="utf-8")
    savecsv("summary.csv",records); savecsv("trace.csv",traces)
    checks=[]
    def check(name,cond): checks.append(dict(test=name,pass_=bool(cond)))
    ix={(r["profile"],r["task"],r["mode"]):r for r in records}
    for p in "AB":
        for t in ("common","unseen"):
            r=ix[p,t,"adapt"];check(p+t+" endpoint within 5 mm",r["steady_error_mm"]<5)
    check("same target requires different joint goals",np.linalg.norm(goal(TARGETS["common"],PROFILES["A"])-goal(TARGETS["common"],PROFILES["B"]))>.15)
    check("reusing A joint angles on B fails",ix["B","common","reuse_A"]["steady_error_mm"]>20)
    check("C common is unreachable",ix["C","common","adapt"]["status"]=="refused_unreachable")
    for p in PROFILES: check(p+" far refused",ix[p,"far","adapt"]["status"]=="refused_unreachable")
    check("A pad has contact",ix["A","pad","adapt"]["contact_frames"]>100)
    check("A pad penetration under 2mm",ix["A","pad","adapt"]["max_penetration_mm"]<2)
    check("B pad has contact",ix["B","pad","adapt"]["contact_frames"]>100)
    check("B pad penetration under 2mm",ix["B","pad","adapt"]["max_penetration_mm"]<2)
    check("weak D is worse common task",ix["D","common","adapt"]["steady_error_mm"]>ix["A","common","adapt"]["steady_error_mm"]+10)
    # Check all force limits and finite traces independently; no claim of hard joint bounds.
    check("all torque caps respected",all(abs(r["tau1_Nm"])<=PROFILES[r["profile"]][-2]+1e-8 and abs(r["tau2_Nm"])<=PROFILES[r["profile"]][-1]+1e-8 for r in traces))
    check("all trace numbers finite",all(np.isfinite(r["err_mm"]) and np.isfinite(r["force_N"]) for r in traces))
    check("joint soft-limit violation < 2deg for all simulated",all(r["max_limit_violation_deg"]<2 for r in records if r["status"]=="simulated"))
    savecsv("checks.csv",checks)
    (P/"parameters.json").write_text(json.dumps({"mujoco":mj.__version__,"numpy":np.__version__,"profiles":PROFILES,"targets":TARGETS,"timestep":DT,"duration_s":4,"q_min":QMIN.tolist(),"q_max":QMAX.tolist(),"unit":"m,kg,Nm,radian","controller":"PD + dynamic bias, clipped commanded torque; not biological"},indent=2),encoding="utf-8")
    print(json.dumps(checks,indent=2));print("passed",sum(c["pass_"] for c in checks),"/",len(checks))
if __name__=="__main__": main()
