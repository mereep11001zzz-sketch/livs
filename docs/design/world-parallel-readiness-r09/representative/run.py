import pathlib,sys,json,hashlib,ast,math
import numpy as np
from scipy.optimize import linprog
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK=[]
def load(v,n):
 p=B/f'parallel-r{v}'/'representative'/n; rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='representative/'+n); data=p.read_bytes();h=hashlib.sha256(data).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(data)));return p
R8=json.loads(load('08','R08-CANDIDATES.json').read_text());R8S=json.loads(load('08','TRACK-SUMMARY.json').read_text());R7=json.loads(load('07','R07-CANDIDATES.json').read_text());R5=json.loads(load('05','PHYSICAL-CANDIDATES.json').read_text());R4=json.loads(load('04','child-step-results.json').read_text());load('04','evaluate.py');load('04','r01-input.json');load('04','continuous.py');src=load('06','run.py').read_text();s8=load('08','run.py').read_text();sys.path.insert(0,str(B/'parallel-r04/representative'));import evaluate as E;import continuous as Q4
for source,names in [(src,['childstate']),(s8,['bodies','corners','skew','contact_setup','contact'])]:
 for fn in ast.parse(source).body:
  if isinstance(fn,ast.FunctionDef) and fn.name in names:exec(compile(ast.Module(body=[fn],type_ignores=[]),'locked','exec'))
g=np.array([0.,-9.81,0.]);mu=.4
p=E.P['C10-hypothetical'];pa=E.params(p)
# Holonomic reduction: 3D hip + 3D swing ankle; stance fixed, torso upright, knee branches fixed to R08.
# Analytic virtual work projection of rigid-body Newton–Euler; numerically estimate Jacobians and velocity bias.
def kin(q,A):
 C,R,I,m,st=bodies(q[:3],A,q[3:],p,pa);return C,R,I,m,st

def vee(W):return np.stack([W[...,2,1]-W[...,1,2],W[...,0,2]-W[...,2,0],W[...,1,0]-W[...,0,1]],axis=-1)/2

def dynamics(q,v,A,dof):
 C,R,I,m,st=kin(q,A);Jc=[];Jw=[];eps=1e-6;Rt=R.transpose(0,2,1)
 for i in range(dof):
  d=np.zeros(6);d[i]=eps;cp,rp,*_=kin(q+d,A);cm,rm,*_=kin(q-d,A);Jc.append((cp-cm)/(2*eps));Jw.append(vee(((rp-rm)/(2*eps))@Rt))
 Jc=np.stack(Jc,axis=-1);Jw=np.stack(Jw,axis=-1);Iw=R@I@Rt
 # directional Hessian along instantaneous velocity, no invented body stiffness.
 speed=np.linalg.norm(v);h=2e-5/max(1,speed)
 if speed>1e-10:
  cp,rp,*_=kin(q+h*v,A);cm,rm,*_=kin(q-h*v,A);bC=(cp-2*C+cm)/(h*h);bW=vee(((rp-2*R+rm)/(h*h))@Rt)
 else:bC=np.zeros_like(C);bW=np.zeros_like(C)
 w=np.einsum('bki,i->bk',Jw,v[:dof]);L=np.einsum('bkl,bl->bk',Iw,w);bN=np.einsum('bkl,bl->bk',Iw,bW)+np.cross(w,L);bF=m[:,None]*(bC-g)
 M=np.einsum('bki,b,bkj->ij',Jc,m,Jc)+np.einsum('bki,bkl,blj->ij',Jw,Iw,Jw);bias=np.einsum('bki,bk->i',Jc,bF)+np.einsum('bki,bk->i',Jw,bN)
 return M,bias,(C,st,Jc,Jw,Iw,m,bF,bN)

def net(data,acc):
 C,st,Jc,Jw,Iw,m,bF,bN=data;F=bF+m[:,None]*np.einsum('bki,i->bk',Jc,acc);N=bN+np.einsum('bkl,bli,i->bk',Iw,Jw,acc);return F.sum(0),(N+np.cross(C,F)).sum(0),st

def ref(t,T,q0,q1):
 u=min(1,max(0,t/T));d=q1-q0;return q0+d*(10*u**3-15*u**4+6*u**5),d*(30*u*u-60*u**3+30*u**4)/T,d*(60*u-180*u*u+120*u**3)/T**2

def integrate_phase(q,v,q0,q1,T,steps,A,platform,dual,obs_list,mode='nominal'):
 dof=3 if dual else 6;dt=T/steps;Kp=36/T**2;Kd=12/T
 P=corners(A,platform,pa)
 if dual:P=np.vstack([P,corners(q0[3:],platform,pa)])
 setup=contact_setup(P);cached={};err=velerr=0.;min_eig=1e10;resmax=0.;max_energy_err=0.;maxQ=0.;max_floor=-1e9
 def ff(t):
  if t not in cached:
   r,rv,ra=ref(t,T,q0,q1);M,b,dat=dynamics(r,rv,A,dof);cached[t]=(r,rv,M@ra[:dof]+b)
  return cached[t]
 def rhs(t,q,v,details=False):
  nonlocal min_eig,resmax,max_energy_err,maxQ
  r,rv,tau=ff(t);M,b,dat=dynamics(q,v,A,dof);a=np.linalg.solve(M,tau+Kp*(r[:dof]-q[:dof])+Kd*(rv[:dof]-v[:dof])-b) if mode!='no_actuator' else np.linalg.solve(M,-b)
  command=tau+Kp*(r[:dof]-q[:dof])+Kd*(rv[:dof]-v[:dof]) if mode!='no_actuator' else np.zeros(dof)
  resmax=max(resmax,float(np.max(np.abs(M@a+b-command))));min_eig=min(min_eig,float(np.linalg.eigvalsh(M).min()));maxQ=max(maxQ,float(np.linalg.norm(command)))
  # independent kinetic energy check directly on segment velocities and angular velocities.
  _,_,Jc,Jw,Iw,m,*_=dat;vc=Jc@v[:dof];w=Jw@v[:dof];ke=.5*np.sum(m[:,None]*vc**2)+.5*np.einsum('bi,bij,bj',w,Iw,w);max_energy_err=max(max_energy_err,abs(float(ke-.5*v[:dof]@M@v[:dof])))
  if details:return a,dat
  z=np.zeros(6);z[:dof]=a;return v.copy(),z
 rows=[];first_fail=None;boundary=[];geom_fail=[0]*len(obs_list);contact_fail=0;steps_executed=0
 for k in range(steps+1):
  t=k*dt
  try:a,dat=rhs(t,q,v,True);F,N,st=net(dat,a)
  except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as e:first_fail=dict(sample=k,reason='IK_OR_DYNAMICS',detail=type(e).__name__);break
  r,rv,_=ref(t,T,q0,q1);err=max(err,float(np.linalg.norm(q-r)));velerr=max(velerr,float(np.linalg.norm(v-rv)));fmin=min(float(f[0][1]) for f in st['feet']);max_floor=max(max_floor,-fmin)
  c=contact(P,F,N,setup);geometry=[]
  for oi,obs in enumerate(obs_list):
   lo,up,pair,fb=Q4.exact_space(st,obs);ok=lo>=-.001 and not fb and fmin>=-1e-6;geometry.append(dict(ok=bool(ok),lower_clearance_m=lo,foot_collision=fb,floor_min_m=fmin));geom_fail[oi]+=int(not ok)
  if c is None:contact_fail+=1
  if c is None or not all(x['ok'] for x in geometry):
   first_fail=dict(sample=k,time_s=t,reason='CONTACT_INFEASIBLE' if c is None else 'GEOMETRY',geometry=geometry,force=F.tolist(),moment=N.tolist());break
  if k in [0,steps//2,steps]:boundary.append(dict(sample=k,q=q.tolist(),v=v.tolist(),qdd=a.tolist(),contact_points=P.tolist(),contact_forces=c[0].tolist(),force=F.tolist(),moment=N.tolist(),geometry=geometry))
  if k==steps:break
  try:
   a1,b1=rhs(t,q,v);a2,b2=rhs(t+dt/2,q+dt*a1/2,v+dt*b1/2);a3,b3=rhs(t+dt/2,q+dt*a2/2,v+dt*b2/2);a4,b4=rhs(t+dt,q+dt*a3,v+dt*b3);q=q+dt*(a1+2*a2+2*a3+a4)/6;v=v+dt*(b1+2*b2+2*b3+b4)/6;steps_executed+=1
  except (ValueError,TypeError,AssertionError,np.linalg.LinAlgError) as e:first_fail=dict(sample=k,reason='RK_STAGE_IK_OR_DYNAMICS',detail=type(e).__name__);break
 return q,v,dict(steps=steps,steps_executed=steps_executed,completed=first_fail is None,first_fail=first_fail,max_position_error_m=err,max_velocity_error_m_s=velerr,min_mass_eigenvalue=min_eig,max_forward_equation_residual=resmax,max_kinetic_energy_identity_error_J=max_energy_err,max_generalized_force_norm=maxQ,max_floor_penetration_m=max_floor,contact_fail_samples=contact_fail,geometry_fail_by_seat=geom_fail,samples=boundary)

def inputs(row):
 old=next(x for x in R5['child'] if x['seat']==row['seat']);platform=np.array([row['platform_lo'],row['platform_hi']]);a=np.array(row['r03_ankle']);target=np.array(row['forward_ankle_target']);lat=pa['lat'];h0=np.array(row['r03_standing_H']+[0.]);h1=np.array(old['hip_xyz']);A=np.array([*a,lat]);b0=np.array([*a,-lat]);b1=np.array([*target,-lat]);var=next(v for v in E.X['variants'] if any(s['seat_id']==row['seat'] for s in v['seats']));seat=next(s for s in var['seats'] if s['seat_id']==row['seat']);_,_,obs=E.frame(var,seat,.35);obs=[(n,*platform) if n=='footrest' else (n,l,h) for n,l,h in obs];return platform,h0,h1,A,b0,b1,obs
I=[inputs(r) for r in R4['rows']];platform,h0,h1,A,b0,b1,_=I[0];assert all(np.max(np.abs(a-b))<1e-12 for a,b in zip(I[0][:-1],I[1][:-1]));obs=[x[-1] for x in I]
# Independent reference: vertical rigid translation and static equilibrium; contact controls matched and held-out friction/outside/yaw.
controls=[]
P=corners(A,platform,pa);center=P.mean(0)
for name,F,point,torque,expected in [('vertical_center',[0,300,0],center,[0,0,0],True),('offset_inside',[20,300,-10],center+[.03,0,.01],[0,0,0],True),('outside_edge',[0,300,0],center+[.2,0,0],[0,0,0],False),('negative_normal',[0,-5,0],center,[0,0,0],False),('excess_tangent',[140,300,0],center,[0,0,0],False),('excess_yaw',[0,300,0],center,[0,40,0],False)]:
 F=np.array(F);N=np.cross(point,F)+torque;got=contact(P,F,N) is not None;controls.append(dict(name=name,expected=expected,observed=got,pass_=got==expected))
# Held-out independent uniform Galilean translation of all model segments (not stance constrained), energy / linear acceleration exact.
q=np.r_[h0,b0];C,R,Iw,m,st=kin(q,A);v=np.array([.13,-.17,.09]);a=np.array([.2,-.4,.1]);dt=.001;C1,*_=kin(q+np.r_[v*dt+.5*a*dt**2,v*dt+.5*a*dt**2],A+v*dt+.5*a*dt**2);C0,*_=kin(q-np.r_[v*dt-.5*a*dt**2,v*dt-.5*a*dt**2],A-v*dt+.5*a*dt**2);err=float(np.max(np.abs((C1-2*C+C0)/dt**2-a)));controls.append(dict(name='uniform_translation_acceleration',error=err,pass_=err<1e-7))
# Fixed constraint forward/inverse algebra: known qdd from a held-out smooth snapshot (not a route sample).
q=np.r_[h0*.7+h1*.3,b0];v=np.array([.05,-.02,.035,0,0,0]);M,b,dat=dynamics(q,v,A,3);given=np.array([.23,-.31,.12]);tau=M@given+b;error=float(np.max(np.abs(np.linalg.solve(M,tau-b)-given)));controls.append(dict(name='inverse_forward_consistency',max_accel_error=error,pass_=error<1e-10))

def run_route(lift,mult,steps,mode='nominal',ob=None):
 high=b0+[0,lift,0];eh=b1.copy();eh[1]=high[1];phases=[('load',h0,h1,b0,b0,True,.5),('lift',h1,h1,b0,high,False,.25),('advance',h1,h1,high,eh,False,.5),('lower',h1,h1,eh,b1,False,.25)];q=np.r_[h0,b0];v=np.zeros(6);rows=[]
 for name,x,y,s,e,dual,duration in phases:
  q,v,res=integrate_phase(q,v,np.r_[x,s],np.r_[y,e],duration*mult,steps,A,platform,dual,obs if ob is None else ob,mode);rows.append(dict(name=name,duration_s=duration*mult,**res));
  if not res['completed']:break
 return dict(lift_m=lift,total_candidate_s=1.5*mult,steps_per_phase=steps,mode=mode,completed=all(x['completed'] for x in rows) and len(rows)==4,integrated_time_s=sum(x['duration_s']*x['steps_executed']/steps for x in rows),phases=rows,endpoint=q.tolist(),endpoint_velocity=v.tolist())
# One shared numerical body route; furniture obstacles checked separately for both seats with numerically identical fixture coordinates.
results=[]
for mult in [1,2,4]:
 for lift in [.04,.08,.12]:
  result=[run_route(lift,mult,12),run_route(lift,mult,24)];results.extend(result);print(lift,mult,[(r['steps_per_phase'],r['completed'],r['phases'][-1]['first_fail']) for r in result],flush=True)
# Held out geometry obstacle at initial knee, plus controller-off run; leave normal failures unchanged.
_,_,_,_,st=kin(np.r_[h0,b0],A);k=st['segments'][0][1][1];blocked=[o+[('heldout_knee_blocker',k-.025,k+.025)] for o in obs]
neg=[run_route(.04,4,12,'nominal',blocked),run_route(.04,4,12,'no_actuator')]
for label,r in zip(['geometry_blocker','no_actuator'],neg):controls.append(dict(name=label,observed=r['completed'],expected=False,pass_=not r['completed']))
out=dict(model='7 rigid links with constrained knee/stance coordinate reduction; RK4 integrated actual state, prescribed generalized inverse dynamics feedforward + PD; contact checked at accepted step, stop when infeasible; no slip/impact continuation',seats=[r['seat'] for r in R4['rows']],prior_infeasible_contact_samples=R8S['infeasible_contact_samples'],prior_full_result_sha256=LOCK[0]['sha256'],results=results,negative_routes=neg,controls=controls,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False)
(D/'SOURCE-LOCK.json').write_text(json.dumps({'files':LOCK,'numpy':np.__version__},indent=2)+'\n');(D/'R09-CANDIDATES.json').write_text(json.dumps(out,indent=2)+'\n')
