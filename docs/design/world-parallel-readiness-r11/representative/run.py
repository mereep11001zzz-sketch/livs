import pathlib,json,hashlib,sys,math
import numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK11=[]
def lock10(n):
 p=B/'parallel-r10'/'representative'/n;rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='representative/'+n);d=p.read_bytes();h=hashlib.sha256(d).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK11.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(d)));return p
P10=json.loads(lock10('TRACK-SUMMARY.json').read_text());C10=json.loads(lock10('R10-COMPLIANT.json').read_text());H10=json.loads(lock10('R10-STRICT-COMPLIANCE.json').read_text());lock10('R10-CANDIDATES.json');lock10('R10-COUPLED-IMPACT.json');lock10('compliant.py');source=lock10('run.py').read_text();exec(compile(source.split('\nresults10=[]\n')[0],str(D/'run.py'),'exec'))
# 9 translation DOFs: hip, former swing ankle, former stance ankle. Both foot positions integrated, not fixed.
# Same seven bodies and upright-torso / fixed foot orientation assumptions; generalized drive is relative to stance, preserving net translational force.
def kin9(q):return bodies(q[:3],q[6:],q[3:6],p,pa)
def dyn9(q,v):
 C,R,I,m,st=kin9(q);Jc=[];Jw=[];eps=1e-6;Rt=R.transpose(0,2,1)
 for i in range(9):
  d=np.zeros(9);d[i]=eps;cp,rp,*_=kin9(q+d);cm,rm,*_=kin9(q-d);Jc.append((cp-cm)/(2*eps));Jw.append(vee(((rp-rm)/(2*eps))@Rt))
 Jc=np.stack(Jc,axis=-1);Jw=np.stack(Jw,axis=-1);Iw=R@I@Rt;speed=np.linalg.norm(v);h=2e-5/max(1,speed)
 if speed>1e-10:
  cp,rp,*_=kin9(q+h*v);cm,rm,*_=kin9(q-h*v);bC=(cp-2*C+cm)/(h*h);bW=vee(((rp-2*R+rm)/(h*h))@Rt)
 else:bC=np.zeros_like(C);bW=np.zeros_like(C)
 w=Jw@v;L=np.einsum('bkl,bl->bk',Iw,w);bN=np.einsum('bkl,bl->bk',Iw,bW)+np.cross(w,L);bF=m[:,None]*(bC-g);M=np.einsum('bki,b,bkj->ij',Jc,m,Jc)+np.einsum('bki,bkl,blj->ij',Jw,Iw,Jw);bias=np.einsum('bki,bk->i',Jc,bF)+np.einsum('bki,bk->i',Jw,bN);return M,bias,(C,st,Jc,Jw,Iw,m,bF,bN)

def tangent_project(W,v,r):
 # metric projection to |px|+|pz|<=r: unconstrained or enumerate four edges, including vertices.
 if r<=0:return np.zeros(2)
 x=-np.linalg.solve(W,v)
 if np.sum(np.abs(x))<=r:return x
 ans=[]
 for a,b in [(1,1),(1,-1),(-1,1),(-1,-1)]:
  x0=np.array([a*r,0.]);d=np.array([-a*r,b*r]);t=np.clip(-float(d@(W@x0+v))/float(d@W@d),0,1);z=x0+t*d;ans.append((.5*z@W@z+v@z,z))
 return min(ans,key=lambda z:z[0])[1]

def solve_contact(M,vfree,gaps,J,h,k=1e8,c=25000.,mu=.4,loops=80):
 # Coupled normal spring/damper on predicted end-state, projected to unilateral end-step separation. Tangential maximum dissipation on L1 cone.
 W=J@np.linalg.solve(M,J.T);u=J@vfree;imp=np.zeros(len(u));active=[];err=1e9
 for it in range(loops):
  old=imp.copy()
  for i,gap in enumerate(gaps):
   t=np.array([3*i,3*i+2]);n=3*i+1
   # update normal using other impulses and no own contribution.
   un=u[n]+W[n]@imp-W[n,n]*imp[n];yf=gap+h*un;den=1+W[n,n]*(k*h*h+c*h);imp[n]=min(max(0.,(-k*h*gap-(k*h*h+c*h)*un)/den),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.
   V=u[t]+W[t]@imp-W[np.ix_(t,t)]@imp[t];imp[t]=tangent_project(W[np.ix_(t,t)],V,mu*imp[n])
  err=float(np.max(np.abs(imp-old)))
  if err<1e-10:break
 vn=vfree+np.linalg.solve(M,J.T@imp);un=J@vn;gnew=np.array(gaps)+h*un[1::3];normal=imp[1::3];
 # independently check converged normal fixed point, cone, no adhesion; tangential work must be nonpositive.
 residual=[];fr=[];work=[]
 for i,gap in enumerate(gaps):
  n=3*i+1;t=np.array([3*i,3*i+2]);without=un[n]-W[n,n]*imp[n];yf=gap+h*without;expected=min(max(0.,(-k*h*gap-(k*h*h+c*h)*without)/(1+W[n,n]*(k*h*h+c*h))),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.;residual.append(abs(imp[n]-expected));fr.append(max(0,float(np.sum(np.abs(imp[t]))-mu*imp[n])));work.append(float(imp[t]@un[t]))
 return vn,imp,gnew,dict(iterations=it+1,iteration_delta_Ns=err,normal_residual_Ns=max(residual),friction_violation_Ns=max(fr),max_tangent_work_J=max(work),min_normal_Ns=float(min(normal)),positive_gap_force=bool(any(g>1e-10 and n>1e-8 for g,n in zip(gnew,normal))))

# Same friction point convention as R08/R10; pressure distribution must produce actual per-foot force and whole-body moment.
def foot_bounds(q,old):
 a=q[6:] if old else q[3:6];lo=a+[-.25*pa['foot_l'],-pa['ankle'],-pa['foot_w']/2];hi=a+[.75*pa['foot_l'],.01,pa['foot_w']/2]
 if old:
  l=np.maximum(lo[[0,2]],platform[0,[0,2]]);h=np.minimum(hi[[0,2]],platform[1,[0,2]]);on=bool(np.all(h>l));y=platform[1,1] if on else 0.;
  if not on:l=lo[[0,2]];h=hi[[0,2]]
 else:l=lo[[0,2]];h=hi[[0,2]];y=0.
 return np.array([[x,y,z] for x in [l[0],h[0]] for z in [l[1],h[1]]]),float(lo[1]-y)

def distribution(points,forces,F,N):
 # Forces are in new-foot/old-foot order. LP reconstructs actual contact corner distribution; no arbitrary moments from actuators.
 P=np.vstack(points);A,U,bd=contact_setup(P);n=len(P);G=np.zeros((6,3*n));G[:3,:12]=np.tile(np.eye(3),4);G[3:,12:]=np.tile(np.eye(3),4);eq=np.vstack([G,A[3:]]);rhs=np.r_[forces.reshape(-1),N];scale=max(1,np.linalg.norm(rhs));z=linprog(np.zeros(3*n),A_ub=U,b_ub=np.zeros(len(U)),A_eq=eq,b_eq=rhs/scale,bounds=bd,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});
 if not z.success:return None
 x=z.x*scale;return x.reshape(2,4,3),float(max(np.max(np.abs(eq@x-rhs)),np.max(np.abs(x.reshape(-1,3).sum(0)-F)))),float(max(0,np.max(U@x)))

# Independent held-out two point-contact block: static settling, positive-gap free separation, opposing tangential slip, asymmetry.
controls11=[]
for name,gaps,vfree,expect in [('static_two',[0,0],[0,-.0981,0,0,-.0981,0],[True,True]),('one_separated',[0,.02],[0,-.0981,0,0,.1,0],[True,False]),('both_separated',[.02,.03],[0,.1,0,0,.1,0],[False,False]),('tangential_slip',[0,0],[1,-.0981,0,-1,-.0981,0],[True,True])]:
 vn,imp,gnew,d=solve_contact(np.eye(6)*2,np.array(vfree),gaps,np.eye(6),.01);active=[x>1e-8 for x in imp[1::3]];controls11.append(dict(name=name,active=active,expected=expect,gaps_m=gnew.tolist(),impulse_Ns=imp.tolist(),diagnostics=d,pass_=bool(active==expect and d['normal_residual_Ns']<1e-8 and d['max_tangent_work_J']<=1e-9 and not d['positive_gap_force'])))
# independent global translation power: sum of relative actuator force must vanish exactly.
base_result=C10['baseline'];assert base_result['completed_original'];qstart=np.r_[base_result['endpoint'],A];vstart=np.r_[base_result['velocity'],np.zeros(3)];J=np.eye(9)[3:9]

def trial(steps,redistribute):
 q=qstart.copy();v=vstart.copy();below=b1.copy();below[1]-=.002;up=b1.copy();up[1]+=.01;shift=np.array([.02,0,-.02]) if redistribute else np.zeros(3);mid=h1+shift;phases=[('settle',h1,mid,b1,below),('hold',mid,mid,below,below),('release',mid,mid,below,up)];rows=[];events=[];active=[False,True];dt=.3/steps
 for name,hx,hy,s,e in phases:
  q0=np.r_[hx,s];q1=np.r_[hy,e];failure=None;samples=[];count=[0,0];maxpen=0;maxeq=0.;maxfr=0.;maxnres=0.;maxpower=0.;maxtrans=0.;reactions=[[],[]];max_shift=0.
  for n in range(steps):
   t=n*dt
   try:
    r,rv,ra=ref(t,.3,q0,q1);Mr,br,dr=dynamics(r,rv,A,6);relative=np.r_[q[:3]-q[6:]+A,q[3:6]-q[6:]+A];relv=np.r_[v[:3]-v[6:],v[3:6]-v[6:]];tau=Mr@(ra+400*(r-relative)+40*(rv-relv))+br;Q=np.r_[tau,-tau[:3]-tau[3:]];maxpower=max(maxpower,float(np.linalg.norm(Q.reshape(3,3).sum(0))));M,b,dat=dyn9(q,v);af=np.linalg.solve(M,Q-b);vfree=v+dt*af;Pnew,gn=foot_bounds(q,False);Pold,go=foot_bounds(q,True);vn,imp,gnew,diag=solve_contact(M,vfree,[gn,go],J,dt);qn=q+dt*vn;a=(vn-v)/dt;F,N,st=net(dat,a);forces=imp.reshape(2,3)/dt;sol=distribution([Pnew,Pold],forces,F,N);stn=childstate(qn[:3],[qn[6:],qn[3:6]],p,pa);geo=[]
    for o in obs:
     lo,upv,pair,fb=Q4.exact_space(stn,o);floor=min(f[0][1] for f in stn['feet']);geo.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),floor_min_m=float(floor),clearance_m=lo,foot_collision=fb))
    eq=float(np.max(np.abs(M@a+b-Q-J.T@imp/dt)));maxeq=max(maxeq,eq);maxfr=max(maxfr,diag['friction_violation_Ns']);maxnres=max(maxnres,diag['normal_residual_Ns']);maxtrans=max(maxtrans,float(np.max(np.abs(F-forces.sum(0)))));maxpen=max(maxpen,-float(min(gnew)));max_shift=max(max_shift,float(np.linalg.norm(qn[6:]-A)))
    newactive=[bool(imp[1]>1e-8),bool(imp[4]>1e-8)];
    for i,(old,now) in enumerate(zip(active,newactive)):
     if old!=now:events.append(dict(phase=name,foot=['new','old'][i],type='activation' if now else 'release',time_s=t+dt,gap_m=float(gnew[i]),impulse_Ns=float(imp[3*i+1]),position_reset_m=0.))
    active=newactive;ok=sol is not None and all(g['ok'] for g in geo) and min(gnew)>=-1e-6 and not diag['positive_gap_force'] and diag['friction_violation_Ns']<1e-8 and diag['normal_residual_Ns']<1e-7 and diag['max_tangent_work_J']<=1e-8 and eq<1e-6 and maxtrans<1e-5
    if not ok:failure=dict(k=n,reason='CONTACT_WRENCH_INFEASIBLE' if sol is None else 'CONTACT_OR_GEOMETRY',gaps_m=gnew.tolist(),forces_N=forces.tolist(),net_force_N=F.tolist(),net_moment_Nm=N.tolist(),geometry=geo,diagnostics=diag,forward_residual=eq,translation_force_error=maxtrans);break
    for i in range(2):count[i]+=int(active[i]);reactions[i].append(float(forces[i,1]))
    if n in [0,steps//2,steps-1] or (events and events[-1]['phase']==name and events[-1]['time_s']==t+dt):samples.append(dict(k=n,gaps_m=gnew.tolist(),foot_forces_N=forces.tolist(),corner_points=[Pnew.tolist(),Pold.tolist()],corner_forces_N=sol[0].tolist(),force_N=F.tolist(),moment_Nm=N.tolist(),force_moment_residual=sol[1],friction_violation=sol[2],geometry=geo,diagnostics=diag))
    q,v=qn,vn
   except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as ex:failure=dict(k=n,reason='IK_OR_DYNAMICS',detail=type(ex).__name__);break
  rows.append(dict(name=name,completed=failure is None,accepted_steps=len(reactions[0]),active_samples=count,max_penetration_m=maxpen,max_forward_residual=maxeq,max_normal_residual_Ns=maxnres,max_friction_violation_Ns=maxfr,max_actuator_net_force_N=maxpower,max_translation_force_error_N=maxtrans,max_stance_shift_m=max_shift,normal_force_history_N=reactions,first_fail=failure,samples=samples))
  if failure:break
 return dict(steps=steps,redistribute=redistribute,hip_target_shift_m=shift.tolist(),completed=len(rows)==3 and all(x['completed'] for x in rows),events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
results11=[]
for shift in [False,True]:
 for n in [120,240]:
  r=trial(n,shift);results11.append(r);print(n,shift,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'SOURCE-LOCK.json').write_text(json.dumps(dict(r10_files=LOCK11,ancestor_r09=LOCK10,ancestors=LOCK,numpy=np.__version__),indent=2)+'\n');(D/'R11-CANDIDATES.json').write_text(json.dumps(dict(scope='9 translation coordinates, integrated both feet, relative drive, coupled unilateral compliant contacts with friction impulses and distributed corner force/moment verification',prior_r10_strict_accepted=[38,75],prior_r10_full_extension_pass=0,prior_r09_baseline_failed=18,prior_r09_additional_failed=7,prior_r08_failed=1050,controls=controls11,results=results11,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False),indent=2,default=lambda x:x.item())+'\n')
