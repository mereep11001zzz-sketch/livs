import pathlib,json,hashlib,sys,math,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK13=[]
def lock12(n):
 p=B/'parallel-r12'/'representative'/n;rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='representative/'+n);d=p.read_bytes();h=hashlib.sha256(d).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK13.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(d)));return p
R12=json.loads(lock12('R12-CLEARANCE.json').read_text());S12=json.loads(lock12('TRACK-SUMMARY.json').read_text());lock12('R12-CONTROLLER.json');lock12('R12-RELEASE.json');lock12('R12-SIMULTANEOUS.json');lock12('R12-PATCH.json');src=lock12('run.py').read_text();lock12('clearance.py');exec(compile(src.split('\nbaseline=[]\n')[0],str(D/'run.py'),'exec'))
# Independent sole-support diagnosis on exact R12 first-failure input, no altered contact geometry.
DIAG=[]
for r in R12['results']:
 f=r['phases'][-1]['first_fail'];d=diagnose(f);DIAG.append(dict(steps=r['steps'],first_fail=f,diagnosis=d))
 print('sole diagnosis',r['steps'],d['axis_subset_feasible'],d['min_L1_moment_residual_Nm'],d['residual_vector_Nm'],flush=True)
# Relative-actuator correction subspace preserves translation: Q=(dH,dS,-dH-dS).
Rmap=np.vstack([np.eye(6),np.c_[-np.eye(3),-np.eye(3)]])

def projected_contact(M,af,vfree,dat,points,gaps,J,h,limit):
 # Exact linearized one-step momentum/normal complementarity, contact corners and stick, with L1-small bounded relative control correction.
 from itertools import product
 C,st,Jc,Jw,Iw,m,*_=dat;P=np.vstack(points);A,U,bd=contact_setup(P);G=np.zeros((6,24));G[:3,:12]=np.tile(np.eye(3),4);G[3:,12:]=np.tile(np.eye(3),4);Dc=h*np.linalg.solve(M,Rmap);Dz=np.linalg.solve(M,J.T@G);DV=np.c_[Dc,Dz];W=J@DV;u=J@vfree;F0,N0,_=net(dat,af);Nm=[]
 for i in range(DV.shape[1]):
  dv=DV[:,i];dp=m[:,None]*(Jc@dv);dN=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);Nm.append(dN.sum(0))
 K=np.c_[np.zeros((3,6)),A[3:]]-np.array(Nm).T;G0=np.array(gaps)+h*u[[1,4]];WW=h*W[[1,4]];best=None
 # 30 variables + six auxiliary absolute correction entries; enumerate active states and enforce sticking under friction cone.
 V=np.c_[np.zeros((len(U),6)),U,np.zeros((len(U),6))];Vabs=np.vstack([np.c_[np.eye(6),np.zeros((6,24)),-np.eye(6)],np.c_[-np.eye(6),np.zeros((6,24)),-np.eye(6)]]);c=np.r_[np.zeros(30),np.ones(6)]
 for active in product([False,True],repeat=2):
  ids=[i for i,a in enumerate(active) if a];off=[i for i,a in enumerate(active) if not a];tan=[3*i+j for i in ids for j in (0,2)];E=np.vstack([K,WW[ids],W[tan]]) if ids else K;rhs=np.r_[h*N0,-G0[ids],-u[tan]];E=np.c_[E,np.zeros((len(E),6))];Bub=np.vstack([V,Vabs,np.c_[-WW[off],np.zeros((len(off),6))]]) if off else np.vstack([V,Vabs]);br=np.r_[np.zeros(len(V)+len(Vabs)),G0[off]];bounds=[(-limit,limit)]*6+[(0,0) if j//12 in off else b for j,b in enumerate(bd)]+[(0,limit)]*6
  fit=linprog(c,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});
  if not fit.success:continue
  x=fit.x;dv=DV@x[:30];vn=vfree+dv;imp=G@x[6:30];gap=np.array(gaps)+h*(J@vn)[[1,4]];work=[imp[3*i:3*i+3][[0,2]]@(J@vn)[3*i:3*i+3][[0,2]] for i in range(2)];err=float(np.max(np.abs(E@x-rhs)));cone=float(max(0,np.max(U@x[6:30])));positive=bool(any(g>1e-10 and n>1e-8 for g,n in zip(gap,imp[1::3])));
  if err>1e-7 or cone>1e-8 or min(gap)<-1e-6 or positive or max(work)>1e-8:continue
  candidate=dict(vn=vn,imp=imp,gap=gap,correction=x[:6],corner_impulse=x[6:30].reshape(2,4,3),diag=dict(active_set=list(active),max_tangent_work_J=float(max(work)),friction_violation_Ns=cone,normal_residual_Ns=err,positive_gap_force=positive,correction_L1_N=float(np.sum(np.abs(x[:6])),),correction_max_N=float(np.max(np.abs(x[:6]))),objective=float(fit.fun)))
  if best is None or fit.fun<best[0]:best=(fit.fun,candidate)
 return None if best is None else best[1]

def plan13(kind):
 ground=b1.copy();up=ground.copy();up[1]+=.01;mid=h1+np.array([.02,0,-.005]);away=ground.copy();away[0]+=.006;upaway=up.copy();upaway[0]+=.006
 # Each phase carries time, hip endpoints, foot endpoints, preload endpoints. Identical R12 baseline plan first.
 common=[('settle',.6,h1,mid,ground,ground,0.,15.),('hold',.6,mid,mid,ground,ground,15.,15.)]
 if kind=='r12':return common+[('unload',.6,mid,h1,ground,away,15.,0.),('lift',.6,h1,h1,away,upaway,0.,0.)]
 if kind=='sequential':return common+[('return',.6,mid,h1,ground,away,15.,12.),('unload',.6,h1,h1,away,away,12.,0.),('lift',.8,h1,h1,away,upaway,0.,0.)]
 if kind=='slow':return common+[('return',.9,mid,h1,ground,away,15.,12.),('unload',.9,h1,h1,away,away,12.,0.),('lift',1.2,h1,h1,away,upaway,0.,0.)]
 if kind=='centered':
  # Hip target moves only 0.5 cm forward and +0.5 cm toward prior stance before load release; explicit alternative, not geometry edit.
  center=h1+np.array([.005,0,.005]);return common+[('return',.9,mid,center,ground,away,15.,12.),('unload',.9,center,center,away,away,12.,0.),('lift',1.2,center,center,away,upaway,0.,0.)]
 raise ValueError(kind)

def trial13(n,kind,limit):
 q=qstart.copy();v=vstart.copy();active=[False,True];events=[];rows=[];plan=plan13(kind);J=np.eye(9)[3:9]
 for name,T,hx,hy,s,e,load0,load1 in plan:
  dt=T/n;q0=np.r_[hx,s];q1=np.r_[hy,e];hist=[];selected=[];failure=None;max_pen=0.;max_corr=0.;corrections=0;counts=[0,0];max_res=0.;max_trans=0.
  for k in range(n):
   t=k*dt
   try:
    r,rv,ra=ref(t,T,q0,q1);Mr,br,_=dynamics(r,rv,A,6);rel=np.r_[q[:3]-q[6:]+A,q[3:6]-q[6:]+A];relv=np.r_[v[:3]-v[6:],v[3:6]-v[6:]];u=t/T;z=10*u**3-15*u**4+6*u**5;tau=Mr@(ra+(36/T**2)*(r-rel)+(12/T)*(rv-relv))+br;tau[4]-=load0+(load1-load0)*z;Q=Rmap@tau;M,b,dat=dyn9(q,v);af=np.linalg.solve(M,Q-b);vfree=v+dt*af;Pnew,gn=foot_bounds(q,False);Pold,go=foot_bounds(q,True);vn,imp,gnew,diag=solve_contact(M,vfree,[gn,go],J,dt);qn=q+dt*vn;a=(vn-v)/dt;F,N,st=net(dat,a);forces=imp.reshape(2,3)/dt;sol=distribution([Pnew,Pold],forces,F,N);correction=np.zeros(6);used=False
    if sol is None and limit>0:
     alt=projected_contact(M,af,vfree,dat,[Pnew,Pold],[gn,go],J,dt,limit)
     if alt is not None:
      vn,imp,gnew,diag,correction=alt['vn'],alt['imp'],alt['gap'],alt['diag'],alt['correction'];Q=Q+Rmap@correction;qn=q+dt*vn;a=(vn-v)/dt;F,N,st=net(dat,a);forces=imp.reshape(2,3)/dt;sol=distribution([Pnew,Pold],forces,F,N);used=True
    stn=childstate(qn[:3],[qn[6:],qn[3:6]],p,pa);geo=[]
    for o in obs:
     lo,upv,pair,fb=Q4.exact_space(stn,o);floor=min(float(f[0][1]) for f in stn['feet']);geo.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),floor_min_m=floor,clearance_m=lo,foot_collision=fb))
    eq=float(np.max(np.abs(M@a+b-Q-J.T@imp/dt)));trans=float(np.max(np.abs(F-forces.sum(0))));max_res=max(max_res,eq);max_trans=max(max_trans,trans);max_pen=max(max_pen,-float(min(gnew)));newactive=[bool(imp[1]>1e-8),bool(imp[4]>1e-8)];
    ok=sol is not None and all(g['ok'] for g in geo) and min(gnew)>=-1e-6 and not diag['positive_gap_force'] and diag['friction_violation_Ns']<1e-8 and diag['normal_residual_Ns']<1e-7 and diag['max_tangent_work_J']<=1e-8 and eq<1e-6 and trans<1e-5 and np.max(np.abs(correction))<=limit+1e-9
    if not ok:failure=dict(k=k,reason='CONTACT_WRENCH_INFEASIBLE' if sol is None else 'CONTACT_OR_GEOMETRY',q=q.tolist(),v=v.tolist(),corner_points=[Pnew.tolist(),Pold.tolist()],gaps_m=gnew.tolist(),forces_N=forces.tolist(),net_force_N=F.tolist(),net_moment_Nm=N.tolist(),geometry=geo,diagnostics=diag,forward_residual=eq,translation_force_error_N=trans);break
    for j,(old,now) in enumerate(zip(active,newactive)):
     if old!=now:events.append(dict(phase=name,foot=['new','old'][j],type='activation' if now else 'release',time_s=t+dt,k=k,gap_m=float(gnew[j]),impulse_Ns=float(imp[3*j+1]),position_reset_m=0.))
    event=active!=newactive;active=newactive;counts=[counts[j]+int(active[j]) for j in range(2)];corrections+=int(used);max_corr=max(max_corr,float(np.max(np.abs(correction))));hist.append(dict(k=k,normal_force_N=forces[:,1].tolist(),gaps_m=gnew.tolist(),correction_max_N=float(np.max(np.abs(correction))),q=qn.tolist(),v=vn.tolist()))
    if k in [0,n//2,n-1] or event or used and corrections==1: selected.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),gaps_m=gnew.tolist(),foot_forces_N=forces.tolist(),corner_points=[Pnew.tolist(),Pold.tolist()],corner_forces_N=sol[0].tolist(),force_N=F.tolist(),moment_Nm=N.tolist(),force_moment_residual=sol[1],friction_violation=sol[2],geometry=geo,diagnostics=diag,correction_N=correction.tolist(),relative_actuator_net_force_N=Rmap@correction if False else (Rmap@correction).reshape(3,3).sum(0).tolist()))
    q,v=qn,vn
   except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as ex:failure=dict(k=k,reason='IK_OR_DYNAMICS',detail=str(ex));break
  rows.append(dict(name=name,duration_s=T,completed=failure is None,accepted_steps=len(hist),active_samples=counts,correction_steps=corrections,max_correction_N=max_corr,max_penetration_m=max_pen,max_forward_residual=max_res,max_translation_force_error_N=max_trans,history=hist,samples=selected,first_fail=failure,endpoint=q.tolist(),velocity=v.tolist()))
  if failure:break
 return dict(steps=n,plan=kind,correction_limit_N=limit,completed=len(rows)==len(plan) and all(p['completed'] for p in rows),events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())

results=[]
# baseline matched R12 and new independent plans / bounded force projection candidates; refinement selection fixed by success then lift time.
cases=[(120,'r12',0),(240,'r12',0),(480,'r12',0),(120,'sequential',0),(120,'slow',0),(120,'centered',0),(120,'r12',20),(120,'r12',50),(120,'sequential',20),(120,'centered',20)]
for n,kind,lim in cases:
 r=trial13(n,kind,lim);results.append(r);print(n,kind,lim,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
# Pick condition from new candidate group by full operation then integrated lift, otherwise progress/received separation.
best=max(results[3:],key=lambda r:(r['completed'],sum(p['duration_s']*p['accepted_steps']/r['steps'] for p in r['phases'] if p['name']=='lift'),len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])))
for n in [240,480]:
 if not any(r['steps']==n and r['plan']==best['plan'] and r['correction_limit_N']==best['correction_limit_N'] for r in results):
  r=trial13(n,best['plan'],best['correction_limit_N']);results.append(r);print('refine',n,best['plan'],best['correction_limit_N'],r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
(D/'R13-CANDIDATES.json').write_text(json.dumps(dict(scope='R12 fixed geometry, sole-support diagnosis, sequential posture/time control and bounded relative control projection with physical contact constraints',diagnosis=DIAG,results=results,selected=dict(plan=best['plan'],correction_limit_N=best['correction_limit_N']),prior_R12_no_full_completion=True,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False),indent=2,default=lambda x:x.item())+'\n');(D/'SOURCE-LOCK.json').write_text(json.dumps(dict(r12_files=LOCK13,ancestor_r11=LOCK12,ancestor_r10=LOCK11,ancestor_r09=LOCK10,ancestor_files=LOCK,numpy=np.__version__),indent=2)+'\n')
