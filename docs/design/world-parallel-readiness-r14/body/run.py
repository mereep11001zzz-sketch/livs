import pathlib,json,hashlib,sys,math,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK14=[]
def lock13(n):
 p=B/'parallel-r13'/'body'/n;rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='body/'+n);d=p.read_bytes();h=hashlib.sha256(d).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/body'/n).read_bytes()).hexdigest();LOCK14.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(d)));return p
# Load exact prior output and entry definitions. R13 body is fixed, no regenerated position starts for bridge.
R13C=json.loads(lock13('R13-CENTER-CONTROL.json').read_text());R13F=json.loads(lock13('R13-FORWARD-FIXTURE.json').read_text());R13B=json.loads(lock13('R13-CANDIDATES.json').read_text());R13S=json.loads(lock13('TRACK-SUMMARY.json').read_text());CT=json.loads(lock13('CENTER-CANDIDATES.json').read_text());lock13('R13-CENTERED-FIXTURE.json');src14=lock13('run.py').read_text();exec(compile(src14.split('\nresults=[]\n')[0],str(D/'run.py'),'exec'))
# Same R13 relative control and 9DOF. Physical projection allows exact forward sliding on new foot, stick on old foot, and release.
def projection14(M,af,vfree,dat,points,gaps,J,h,limit,mode='auto',slide_velocity=0.,safe_x=None,q=None):
 from itertools import product
 C,st,Jc,Jw,Iw,m,*_=dat;P=np.vstack(points);AA,U,bd=contact_setup(P);G=np.zeros((6,24));G[:3,:12]=np.tile(np.eye(3),4);G[3:,12:]=np.tile(np.eye(3),4);Dc=h*np.linalg.solve(M,Rmap);Dz=np.linalg.solve(M,J.T@G);DV=np.c_[Dc,Dz];W=J@DV;u=J@vfree;F0,N0,_=net(dat,af);Nm=[]
 for i in range(DV.shape[1]):
  dv=DV[:,i];dp=m[:,None]*(Jc@dv);dN=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);Nm.append(dN.sum(0))
 K=np.c_[np.zeros((3,6)),AA[3:]]-np.array(Nm).T;G0=np.array(gaps)+h*u[[1,4]];WW=h*W[[1,4]];best=None;V=np.c_[np.zeros((len(U),6)),U,np.zeros((len(U),6))];Vabs=np.vstack([np.c_[np.eye(6),np.zeros((6,24)),-np.eye(6)],np.c_[-np.eye(6),np.zeros((6,24)),-np.eye(6)]]);c=np.r_[np.zeros(30),np.ones(6)]
 # mode slide forces both normal contacts active and exact prescribed forward tangential end velocity; active sliding friction saturation.
 # Other modes enumerate new contact or separation and keep old contact as a physical candidate; no coordinate clamp.
 for active in product([False,True],repeat=2):
  if mode=='slide' and active!=(True,True):continue
  if mode=='both-stick' and active!=(True,True):continue
  if mode=='sole' and active!=(False,True):continue
  ids=[i for i,a in enumerate(active) if a];off=[i for i,a in enumerate(active) if not a];E=[*K];rhs=list(h*N0)
  for i in ids:
   E.append(WW[i]);rhs.append(-G0[i]);
   if mode=='slide' and i==0 and slide_velocity>1e-12:
    E.extend([W[0],W[2]]);rhs.extend([slide_velocity-u[0],-u[2]])
    # Direction +x slip: force exactly opposite at maximum L1 friction; no tangential z net force.
    E.append(np.r_[np.zeros(6),G[0]+.4*G[1]]);rhs.append(0.);E.append(np.r_[np.zeros(6),G[2]]);rhs.append(0.)
   else:
    for j in [3*i,3*i+2]:E.append(W[j]);rhs.append(-u[j])
  E=np.c_[np.array(E),np.zeros((len(E),6))];rhs=np.array(rhs);Bub=np.vstack([V,Vabs,np.c_[-WW[off],np.zeros((len(off),6))]]) if off else np.vstack([V,Vabs]);br=np.r_[np.zeros(len(V)+len(Vabs)),G0[off]]
  if safe_x is not None and q is not None:
   # A conservative *motion planning* guard against approaching the old platform edge. Force solution must satisfy it; no position correction.
   # q_new_x >= safe_x uses actual q+h*vnew, not geometry/margin edits. If currently behind guard, choose non-backward instead until physically moved.
   xmin=min(float(q[3]),safe_x);Bub=np.vstack([Bub,np.r_[-h*W[0],np.zeros(6)]]);br=np.r_[br,float(q[3]+h*u[0]-xmin)]
  bounds=[(-limit,limit)]*6+[(0,0) if j//12 in off else b for j,b in enumerate(bd)]+[(0,limit)]*6
  fit=linprog(c,A_ub=Bub,b_ub=br,A_eq=E,b_eq=rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});
  if not fit.success:continue
  x=fit.x;vn=vfree+DV@x[:30];imp=G@x[6:30];gap=np.array(gaps)+h*(J@vn)[[1,4]];work=[float(imp[3*i:3*i+3][[0,2]]@(J@vn)[3*i:3*i+3][[0,2]]) for i in range(2)];err=float(np.max(np.abs(E@x-rhs)));fr=float(max(0,np.max(U@x[6:30])));pos=bool(any(g>1e-10 and n>1e-8 for g,n in zip(gap,imp[1::3])));
  if err>1e-7 or fr>1e-8 or min(gap)<-1e-6 or pos or max(work)>1e-8:continue
  z=dict(vn=vn,imp=imp,gap=gap,correction=x[:6],corner_impulse=x[6:30].reshape(2,4,3),diag=dict(active_set=list(active),max_tangent_work_J=max(work),friction_violation_Ns=fr,normal_residual_Ns=err,positive_gap_force=pos,correction_max_N=float(np.max(np.abs(x[:6]))),objective=float(fit.fun),mode=mode,slide_target_m_s=slide_velocity,actual_slide_m_s=float((J@vn)[0])))
  if best is None or fit.fun<best[0]:best=(fit.fun,z)
 return None if best is None else best[1]

def center_start(n):
 rr=next(r for r in R13C['results'] if r['steps']==n and r['plan']=='com-3' and r['correction_limit_N']==20);ph=next(p for p in rr['phases'] if p['name']=='center');assert ph['completed'];return np.array(ph['endpoint']),np.array(ph['velocity']),rr

def forward_start(n):
 rr=next(r for r in R13F['results'] if r['steps']==n);assert rr['completed'];return np.array(rr['endpoint']),np.array(rr['velocity']),rr

def ext_trial(n,case,limit):
 target=np.array(next(x['hip_target_m'] for x in CT['rows'] if abs(x['drop_m']-.03)<1e-12));J=np.eye(9)[3:9];ground=b1.copy();away=ground.copy();away[0]+=.006;up=away.copy();up[0]+=.006;up[1]+=.01;rows=[];events=[];active=[True,True];start_kind='center';startq,startv,prior=center_start(n);q=startq.copy();v=startv.copy();
 if case.startswith('terminal'):
  if n==120:return dict(steps=n,case=case,limit_N=limit,skipped=True,reason='R13 forward fixture 120 negative; no fabricated positive continuation')
  start_kind='forward';startq,startv,prior=forward_start(n);q=startq.copy();v=startv.copy();active=[False,True];phases=[('terminal',1.8,target,target,up,up,0.,0.,'sole')]
 else:
  # Continue exact accepted center state. Shift foot from its actual x to the fixed +6mm goal; no snap of q/v.
  actualground=q[3:6].copy();actualground[1]=ground[1];actualground[2]=ground[2];duration=1.2 if case in ['slow-slide','slow-bridge'] else .9
  preload=4. if case=='low-load' else 8. if case=='slow-bridge' else 12.
  phases=[('slide',duration,target,target,actualground,away,12.,preload,'slide'),('stabilize',.9,target,target,away,away,preload,preload,'both-stick'),('unload',.9,target,target,away,away,preload,0.,'auto'),('lift',1.2,target,target,away,up,0.,0.,'sole'),('terminal',1.8,target,target,up,up,0.,0.,'sole')]
  if case=='stick-first':phases=[('brake-center',.9,target,target,actualground,actualground,12.,12.,'both-stick')]+phases
 safe=platform[1,0]+.25*pa['foot_l'];max_release_gap=0.
 for name,T,hx,hy,s,e,l0,l1,mode in phases:
  dt=T/n;q0=np.r_[hx,s];q1=np.r_[hy,e];hist=[];selected=[];failure=None;counts=[0,0];max_pen=0.;max_corr=0.;max_res=0.;max_trans=0.;corrections=0
  for k in range(n):
   t=k*dt
   try:
    r,rv,ra=ref(t,T,q0,q1);Mr,br,_=dynamics(r,rv,A,6);rel=np.r_[q[:3]-q[6:]+A,q[3:6]-q[6:]+A];relv=np.r_[v[:3]-v[6:],v[3:6]-v[6:]];u=t/T;z=10*u**3-15*u**4+6*u**5;tau=Mr@(ra+(36/T**2)*(r-rel)+(12/T)*(rv-relv))+br;tau[4]-=l0+(l1-l0)*z;Q=Rmap@tau;M,b,dat=dyn9(q,v);af=np.linalg.solve(M,Q-b);vfree=v+dt*af;Pn,gn=foot_bounds(q,False);Po,go=foot_bounds(q,True)
    # Slide follows exact sampled velocity of displacement, integrated from actual initial x. Last sample velocity0 at t+dt=T. No coordinate reset.
    slide_v=0.
    if mode=='slide':
     # exact interval integral of quintic displacement, so prescribed endpoint velocities realize the scheduled spatial movement without position assignment.
     u0=k/n;u1=(k+1)/n;s0=10*u0**3-15*u0**4+6*u0**5;s1=10*u1**3-15*u1**4+6*u1**5;slide_v=max(0.,float((e[0]-s[0])*(s1-s0)/dt))
    alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q)
    if alt is None:failure=dict(k=k,reason='NO_PHYSICAL_CONTROL_SOLUTION',mode=mode,q=q.tolist(),v=v.tolist(),slide_target_m_s=slide_v);break
    vn,imp,gnew,diag,cor=alt['vn'],alt['imp'],alt['gap'],alt['diag'],alt['correction'];Q=Q+Rmap@cor;qn=q+dt*vn;a=(vn-v)/dt;F,N,st=net(dat,a);forces=imp.reshape(2,3)/dt;sol=distribution([Pn,Po],forces,F,N);stn=childstate(qn[:3],[qn[6:],qn[3:6]],p,pa);geo=[]
    for o in obs:
     lo,upv,pair,fb=Q4.exact_space(stn,o);floor=min(float(f[0][1]) for f in stn['feet']);geo.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),floor_min_m=floor,clearance_m=lo,foot_collision=fb))
    eq=float(np.max(np.abs(M@a+b-Q-J.T@imp/dt)));trans=float(np.max(np.abs(F-forces.sum(0))));max_res=max(max_res,eq);max_trans=max(max_trans,trans);max_pen=max(max_pen,-float(min(gnew)));newactive=[bool(imp[1]>1e-8),bool(imp[4]>1e-8)];ok=sol is not None and all(g['ok'] for g in geo) and min(gnew)>=-1e-6 and not diag['positive_gap_force'] and diag['friction_violation_Ns']<1e-8 and diag['normal_residual_Ns']<1e-7 and diag['max_tangent_work_J']<=1e-8 and eq<1e-6 and trans<1e-5 and np.max(np.abs(cor))<=limit+1e-9
    if not ok:failure=dict(k=k,reason='CONTACT_WRENCH_INFEASIBLE' if sol is None else 'CONTACT_OR_GEOMETRY',q=q.tolist(),v=v.tolist(),gaps_m=gnew.tolist(),forces_N=forces.tolist(),moment_Nm=N.tolist(),geometry=geo,diagnostics=diag,forward_residual=eq,translation_force_error_N=trans);break
    event=active!=newactive
    for i,(old,now) in enumerate(zip(active,newactive)):
     if old!=now:events.append(dict(phase=name,foot=['new','old'][i],type='activation' if now else 'release',time_s=t+dt,k=k,gap_m=float(gnew[i]),impulse_Ns=float(imp[3*i+1]),position_reset_m=0.))
    active=newactive;counts=[counts[i]+int(active[i]) for i in range(2)];max_corr=max(max_corr,float(np.max(np.abs(cor))));corrections+=int(np.max(np.abs(cor))>1e-8);hist.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),normal_force_N=forces[:,1].tolist(),gaps_m=gnew.tolist(),correction_max_N=float(np.max(np.abs(cor))),relative_force_net_N=Q.reshape(3,3).sum(0).tolist(),slide_target_m_s=slide_v,actual_slide_m_s=float(vn[3])))
    if k in [0,n//2,n-1] or event:selected.append(dict(k=k,q=qn.tolist(),v=vn.tolist(),corner_points=[Pn.tolist(),Po.tolist()],corner_forces_N=sol[0].tolist(),foot_forces_N=forces.tolist(),force_N=F.tolist(),moment_Nm=N.tolist(),geometry=geo,diagnostics=diag,correction_N=cor.tolist(),gaps_m=gnew.tolist()))
    q,v=qn,vn
   except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as ex:failure=dict(k=k,reason='IK_OR_DYNAMICS',detail=str(ex));break
  rows.append(dict(name=name,duration_s=T,completed=failure is None,accepted_steps=len(hist),active_samples=counts,correction_steps=corrections,max_correction_N=max_corr,max_penetration_m=max_pen,max_forward_residual=max_res,max_translation_force_error_N=max_trans,history=hist,samples=selected,first_fail=failure,endpoint=q.tolist(),velocity=v.tolist()))
  if failure:break
 # Terminal pass is additional stringent condition, not just phase completion. Must hold all terminal samples sole support, end speed <=1mm/s, gap>=8mm.
 full=len(rows)==len(phases) and all(x['completed'] for x in rows);terminal=bool(full and rows[-1]['name']=='terminal' and rows[-1]['active_samples']==[0,n] and np.max(np.abs(v))<=.001 and q[4]-pa['ankle']>=.008)
 return dict(steps=n,case=case,limit_N=limit,start_kind=start_kind,initial_q=startq.tolist(),initial_v=startv.tolist(),completed=full,terminal_hold_pass=terminal,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
# Checkpoint every run; identical saved source starts. Candidate selection fixed by terminal pass, later phases then accepted progress.
cases=[(120,'bridge',20),(120,'bridge',50),(120,'low-load',20),(120,'slow-bridge',20),(120,'stick-first',20),(240,'terminal',20),(480,'terminal',20)];results=[]
for i,(n,case,lim) in enumerate(cases):
 r=ext_trial(n,case,lim);results.append(r);print(n,case,lim,r.get('completed'),r.get('terminal_hold_pass'),[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r.get('phases',[])],flush=True);(D/f'R14-RUN-{i:02}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
best=max([r for r in results if r['start_kind']=='center'],key=lambda r:(r['terminal_hold_pass'],r['completed'],len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])));sel=dict(case=best['case'],limit_N=best['limit_N']);
for n in [240,480]:
 r=ext_trial(n,best['case'],best['limit_N']);results.append(r);i=len(results)-1;print('refine',n,best['case'],best['limit_N'],r['completed'],r['terminal_hold_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True);(D/f'R14-RUN-{i:02}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
(D/'R14-CANDIDATES.json').write_text(json.dumps(dict(scope='continuous extension from exact R13 centered-transition endpoint; forward sliding friction and relative control projection, terminal stop/hold; independent fixture terminal comparison',results=results,selected=sel,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False),indent=2,default=lambda x:x.item())+'\n');(D/'SOURCE-LOCK.json').write_text(json.dumps(dict(r13_files=LOCK14,ancestor_r12=LOCK13,ancestor_r11=LOCK12,ancestor_r10=LOCK11,ancestor_r09=LOCK10,ancestor_files=LOCK,numpy=np.__version__),indent=2)+'\n')
