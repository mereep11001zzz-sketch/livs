import pathlib,json,hashlib,sys,math,ast
import numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK10=[]
def locked9(n):
 p=B/'parallel-r09'/'representative'/n;rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='representative/'+n);d=p.read_bytes();h=hashlib.sha256(d).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK10.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(d)));return p
prior=json.loads(locked9('TRACK-SUMMARY.json').read_text());priorR=json.loads(locked9('R09-CANDIDATES.json').read_text());priorM=json.loads(locked9('R09-MASS-CONTROLLER.json').read_text());locked9('R09-REFINEMENT.json');source=locked9('run.py').read_text();locked9('controller.py')
# Import locked R09 definitions only, not its experiments. Rebind file to R10 for source root.
base=source.split('\nresults=[]\n')[0];exec(compile(base,str(D/'run.py'),'exec'))
# independent positive-normal impact; physical generalized velocity jump, no position reset.
def impulse(M,j,v,e=0.):
 d=np.linalg.solve(M,j);W=float(j@d);vn=float(j@v);assert W>0 and vn<0;L=-(1+e)*vn/W;new=v+d*L;loss=.5*(v@M@v-new@M@new);return new,L,loss

def contact_acc(M,a,j):
 d=np.linalg.solve(M,j);W=float(j@d);L=-float(j@a)/W;return (a+d*L,L) if L>0 else (a,0.)

def rk4(rhs,t,q,v,h):
 x1,y1=rhs(t,q,v);x2,y2=rhs(t+h/2,q+h*x1/2,v+h*y1/2);x3,y3=rhs(t+h/2,q+h*x2/2,v+h*y2/2);x4,y4=rhs(t+h,q+h*x3,v+h*y3);return q+h*(x1+2*x2+2*x3+x4)/6,v+h*(y1+2*y2+2*y3+y4)/6
# scalar free-flight analytic positive contact: event root from integrated coordinates, never assign gap.
def event_root(step,q,v,j,gap,dt):
 lo,hi=0.,dt
 for _ in range(30):
  mid=(lo+hi)/2;qq,vv=step(mid)
  if gap(qq)>=0:lo=mid
  else:hi=mid
 qq,vv=step(lo);return lo,qq,vv,hi-lo
controls10=[]
for N in [10,20,40]:
 m=2.;g0=9.81;drop_h=.1;q=np.array([drop_h]);v=np.array([0.]);t=0.;dt=.3/N;hit=None
 for _ in range(N):
  rec=lambda h:rk4(lambda t,q,v:(v,np.array([-g0])),t,q,v,h)
  q1,v1=rec(dt)
  if q1[0]<0:
   tt,qh,vh,br=event_root(rec,q,v,np.array([1.]),lambda x:x[0],dt);vp,L,loss=impulse(np.array([[m]]),np.array([1.]),vh,.2);hit=(t+tt,qh[0],vh[0],vp[0],L,loss,br);break
  q,v=q1,v1;t+=dt
 exact=math.sqrt(2*drop_h/g0);vel=-g0*exact;err=abs(hit[0]-exact);controls10.append(dict(name=f'analytic_drop_{N}',impact_time_error_s=err,gap_m=hit[1],velocity_error_m_s=abs(hit[2]-vel),post_velocity_m_s=hit[3],impulse_Ns=hit[4],energy_loss_J=hit[5],root_bracket_s=hit[6],pass_=err<1e-8 and hit[1]>=0 and hit[1]<1e-8 and abs(hit[3]+.2*vel)<1e-7 and abs(hit[4]+m*1.2*vel)<1e-7))
for free,expect in [(-9.81,19.62),(2.,0.)]:
 ac,L=contact_acc(np.array([[2.]]),np.array([free]),np.array([1.]));controls10.append(dict(name=f'analytic_unilateral_{free}',reaction_N=L,accel_m_s2=float(ac[0]),pass_=abs(L-expect)<1e-12 and abs(ac[0]-max(free,0))<1e-12))

# Shared R09 geometry, no reset across phases. R09 mass-weighted reference PD plus normal-contact state machine.
# The stance ankle stays constrained throughout; all new floor forces are frictionless, stance LP still mu=.4.
def integrate10(q,v,q0,q1,T,steps,A,platform,dual,obs_list,active,phase_name):
 dof=3 if dual else 6;dt=T/steps;Kp=36/T**2;Kd=12/T;P=corners(A,platform,pa)
 if dual:P=np.vstack([P,corners(q0[3:],platform,pa)])
 setup=contact_setup(P);cached={};maxerr=0.;resmax=0.;geom_fail=0;events=[];samples=[];first_fail=None;steps_executed=0;max_impulse_balance=0.;max_gap_active=0.;episode_contact_samples=0;gap=lambda q:float(q[4]-pa['ankle']);j=np.array([0.,0,0,0,1,0]);max_lam=0.;min_freegap=1e9
 def ff(t):
  if t not in cached:
   r,rv,ra=ref(t,T,q0,q1);M,b,dat=dynamics(r,rv,A,dof);cached[t]=(r,rv,M@ra[:dof]+b,M)
  return cached[t]
 def rhs(t,q,v,con,details=False):
  nonlocal resmax
  r,rv,tau,Mr=ff(t);M,b,dat=dynamics(q,v,A,dof);command=tau+Mr@(Kp*(r[:dof]-q[:dof])+Kd*(rv[:dof]-v[:dof]));af=np.linalg.solve(M,command-b);a,lam=contact_acc(M,af,j) if con and not dual else (af,0.)
  resmax=max(resmax,float(np.max(np.abs(M@a+b-command-(j*lam if not dual else 0)))))
  if details:return a,lam,dat,M,af
  z=np.zeros(6);z[:dof]=a;return v.copy(),z
 def floorpoint(q):return np.array([q[3],0.,q[5]])
 def check(t,q,v,con,k):
  nonlocal maxerr,max_gap_active,max_lam,min_freegap,episode_contact_samples
  a,lam,dat,M,af=rhs(t,q,v,con,True);F,N,st=net(dat,a);r,rv,_,_=ff(t);maxerr=max(maxerr,float(np.linalg.norm(q-r)));gapv=gap(q);min_freegap=min(min_freegap,gapv);max_lam=max(max_lam,lam)
  # Floor normal applied at sole below ankle; remaining wrench must be achievable by stance.
  floorF=np.array([0,lam,0]);floorN=np.cross(floorpoint(q),floorF);c=contact(P,F-floorF,N-floorN,setup);geo=[]
  for o in obs_list:
   lo,up,pair,fb=Q4.exact_space(st,o);floor=min(float(f[0][1]) for f in st['feet']);ok=lo>=-.001 and not fb and floor>=-1e-6;geo.append(dict(ok=bool(ok),clearance_m=lo,floor_min_m=floor,foot_collision=fb))
  if con:
   episode_contact_samples+=1;max_gap_active=max(max_gap_active,abs(gapv));
  good=bool(c is not None and all(x['ok'] for x in geo) and (not con or abs(gapv)<=1e-6) and lam>=0)
  d=dict(k=k,time_s=t,gap_m=gapv,normal_velocity_m_s=float(v[4]),active=con,normal_force_N=lam,free_normal_acceleration_m_s2=float(af[4]) if not dual else None,total_force_N=F.tolist(),total_moment_Nm=N.tolist(),floor_force_N=floorF.tolist(),floor_moment_Nm=floorN.tolist(),geometry=geo,stance_ok=c is not None)
  if c is not None:d.update(stance_points=P.tolist(),stance_forces_N=c[0].tolist(),balance_residual=c[1])
  if not good:d['reason']='STANCE_INFEASIBLE' if c is None else 'GEOMETRY_OR_GAP'
  return good,d,lam
 for k in range(steps+1):
  t=k*dt
  try:
   good,d,lam=check(t,q,v,active,k)
   if active and lam<=0:
    events.append(dict(type='release',time_s=t,gap_m=gap(q),normal_velocity_m_s=float(v[4]),normal_force_N=lam));active=False
   if not good:first_fail=d;break
   if k in [0,steps//2,steps] or active:samples.append(d)
   if k==steps:break
   f=lambda t,q,v:rhs(t,q,v,active)
   qn,vn=rk4(f,t,q,v,dt)
   if not active and not dual and gap(q)>=0 and gap(qn)<0:
    # bracket free-flight crossing, retain integrated nonnegative-side position to nanometre scale.
    step=lambda h:rk4(lambda u,x,y:rhs(u,x,y,False),t,q,v,h)
    tt,qe,ve,br=event_root(step,q,v,j,gap,dt);a,la,dat,M,af=rhs(t+tt,qe,ve,False,True)
    if ve[4]>=0:first_fail=dict(reason='EVENT_NORMAL_VELOCITY',time_s=t+tt);break
    vp,L,loss=impulse(M,j,ve);C,st,Jc,Jw,Iw,m,*_=dat;dv=vp-ve;dp=m[:,None]*(Jc@dv);dH=np.cross(C,dp)+np.einsum('bij,bj->bi',Iw,Jw@dv);Fimp=dp.sum(0)-np.array([0,L,0]);Nimp=dH.sum(0)-np.cross(floorpoint(qe),[0,L,0]);ci=contact(P,Fimp,Nimp,setup)
    ev=dict(type='impact',time_s=t+tt,gap_m=gap(qe),root_bracket_s=br,pre_velocity_m_s=float(ve[4]),post_velocity_m_s=float(vp[4]),impulse_Ns=L,energy_loss_J=float(loss),position_reset_m=0.,stance_impulse_feasible=ci is not None,remaining_stance_impulse_Ns=Fimp.tolist(),remaining_stance_angular_impulse_Nms=Nimp.tolist())
    if ci is not None:ev.update(stance_points=P.tolist(),stance_impulses_Ns=ci[0].tolist(),stance_impulse_balance=ci[1]);max_impulse_balance=max(max_impulse_balance,ci[1])
    events.append(ev)
    if ci is None:first_fail=dict(reason='IMPACT_STANCE_INFEASIBLE',time_s=t+tt);break
    active=True;remaining=dt-tt;qn,vn=rk4(lambda u,x,y:rhs(u,x,y,True),t+tt,qe,vp,remaining)
   elif not active and not dual and gap(qn)<-1e-6:first_fail=dict(reason='UNBRACKETED_GAP',time_s=t+dt,gap_m=gap(qn));break
   q,v=qn,vn;steps_executed+=1
  except (TypeError,ValueError,np.linalg.LinAlgError,AssertionError) as e:first_fail=dict(reason='IK_OR_DYNAMICS',detail=type(e).__name__,time_s=t);break
 return q,v,active,dict(name=phase_name,steps=steps,steps_executed=steps_executed,completed=first_fail is None,first_fail=first_fail,events=events,accepted_sample_evidence=samples,max_tracking_error_m=maxerr,max_forward_equation_residual=resmax,max_active_gap_m=max_gap_active,max_contact_force_N=max_lam,min_gap_m=min_freegap,active_samples=episode_contact_samples,max_impulse_balance_residual=max_impulse_balance)

def route10(lift,mult,steps,extension=False):
 high=b0+[0,lift,0];eh=b1.copy();eh[1]=high[1];phases=[('load',h0,h1,b0,b0,True,.5*mult),('lift',h1,h1,b0,high,False,.25*mult),('advance',h1,h1,high,eh,False,.5*mult),('lower',h1,h1,eh,b1,False,.25*mult)];q=np.r_[h0,b0];v=np.zeros(6);active=False;rows=[]
 if extension:
  # Separate benign contact exercise after unchanged four phases: commanded virtual spring 2mm below floor, then 10mm above.
  # Actual geometry must never cross floor tolerance; target is not a coordinate reset.
  below=b1.copy();below[1]-=.002;up=b1.copy();up[1]+=.01;phases.extend([('contact_settle',h1,h1,b1,below,False,.3),('contact_hold',h1,h1,below,below,False,.3),('release_lift',h1,h1,below,up,False,.3)])
 for name,hx,hy,s,e,dual,T in phases:
  q,v,active,r=integrate10(q,v,np.r_[hx,s],np.r_[hy,e],T,steps,A,platform,dual,obs,active,name);rows.append(dict(duration_s=T,**r));
  if not r['completed']:break
 return dict(lift_m=lift,duration_s=1.5*mult,steps=steps,extension=extension,completed_original=len(rows)>=4 and all(r['completed'] for r in rows[:4]),completed_all=len(rows)==len(phases) and all(r['completed'] for r in rows),phases=rows,endpoint=q.tolist(),velocity=v.tolist())
results10=[]
for lift,mult,steps,extra in [(.04,1,24,False),(.04,2,24,True),(.04,2,48,True),(.08,2,24,False),(.04,4,24,False),(.04,4,48,False)]:
 r=route10(lift,mult,steps,extra);results10.append(r);print(lift,mult,steps,extra,r['completed_original'],r['completed_all'],r['phases'][-1]['first_fail'],[(p['name'],[(e['type'],e['time_s']) for e in p['events']]) for p in r['phases']],flush=True)
(D/'SOURCE-LOCK.json').write_text(json.dumps({'r09_files':LOCK10,'ancestor_files':LOCK,'numpy':np.__version__},indent=2)+'\n');(D/'R10-CANDIDATES.json').write_text(json.dumps(dict(scope='constrained seven-link forward dynamics with unilateral floor normal, event-root impact and release, fixed stance LP; no position clipping',prior_R09_failed_base_runs=18,prior_R09_additional_failed=7,prior_R08_failed_samples=prior['prior_infeasible_contact_samples'],results=results10,controls=controls10,actual_body_actions=0,actual_action_time_measured=False,production_authorization=False),indent=2,default=lambda x:x.item())+'\n')
