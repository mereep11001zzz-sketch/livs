# Distinct physical tracking-control comparison: optimize relative end velocity in same force/impulse LP, never assign q or v directly.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\ncases=[(120,')[0]
src=src.replace("safe_x=None,q=None):","safe_x=None,q=None,track_cmd=None,track_weight=1500.):")
old="fit=linprog(c,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});"
new="""if track_cmd is not None:
   # Desired relative velocity is a target only. Actual feasible force/impulse solution minimizes its absolute residual, bounded control correction.
   Jr=np.c_[np.eye(6),-np.vstack([np.eye(3),np.eye(3)])];Vrel=Jr@DV;ur=Jr@vfree;E=np.c_[E,np.zeros((len(E),6))];Bub=np.c_[Bub,np.zeros((len(Bub),6))];Bub=np.vstack([Bub,np.c_[Vrel,np.zeros((6,6)),-np.eye(6)],np.c_[-Vrel,np.zeros((6,6)),-np.eye(6)]]);br=np.r_[br,track_cmd-ur,ur-track_cmd];bounds=bounds+[(0,None)]*6;obj=np.r_[c,np.ones(6)*track_weight]
  else:obj=c
  fit=linprog(obj,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});"""
assert old in src;src=src.replace(old,new)
# Non-slip/slide same; tracking only during unload/lift/terminal so preserve actual bridge sliding/hold.
old="alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q)"
new="""track=None
    if name in ['unload','lift','terminal']:
     goal=rv+4.*(r-rel);goal=np.clip(goal,-.04,.04);track=relv+np.clip(goal-relv,-.8*dt,.8*dt)
    alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q,track,1500.)"""
assert old in src;src=src.replace(old,new).replace("('terminal',1.8,target,target,up,up,0.,0.,'sole')","('terminal',2.4,target,target,up,up,0.,0.,'sole')")
exec(compile(src,str(D/'tracked.py'),'exec'))
results=[]
for i,(n,case,lim) in enumerate([(120,'bridge',20),(120,'bridge',50),(120,'low-load',20),(240,'terminal',20),(480,'terminal',20)]):
 r=ext_trial(n,case,lim);results.append(r);print(n,case,lim,r.get('completed'),r.get('terminal_hold_pass'),[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r.get('phases',[])],flush=True);(D/f'R14-TRACKED-RUN-{i:02}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
best=max([r for r in results if r['start_kind']=='center'],key=lambda r:(r['terminal_hold_pass'],r['completed'],len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])));sel=dict(case=best['case'],limit_N=best['limit_N'])
for n in [240,480]:
 r=ext_trial(n,best['case'],best['limit_N']);results.append(r);i=len(results)-1;print('refine',n,best['case'],best['limit_N'],r['completed'],r['terminal_hold_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True);(D/f'R14-TRACKED-RUN-{i:02}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
(D/'R14-TRACKED.json').write_text(json.dumps(dict(scope='bridge and terminal control with physical end-velocity residual minimization, same geometry/force bounds',results=results,selected=sel),indent=2,default=lambda x:x.item())+'\n')
