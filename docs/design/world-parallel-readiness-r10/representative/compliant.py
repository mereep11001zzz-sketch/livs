# Alternative implicit compliant normal contact (same geometry thresholds); no forced coordinate projection.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nresults10=[]\n')[0];exec(compile(src,str(D/'run.py'),'exec'))
# Reuse one identical original 3-second trajectory. Extend only after four phases, not overwrite R09/R10 failed routes.
base_result=route10(.04,2,24,False);assert base_result['completed_original'];q_start=np.array(base_result['endpoint']);v_start=np.array(base_result['velocity']);J=np.array([0.,0,0,0,1,0]);P=corners(A,platform,pa);setup=contact_setup(P)
def penalty_implicit(M,a,v,q,h,k=1e8,damping=25000.):
 direction=np.linalg.solve(M,J);W=float(J@direction);vf=v+h*a;yf=float(q[4]-pa['ankle']+h*vf[4]);den=1+W*(k*h*h+damping*h);lam=max(0.,(-k*yf-damping*vf[4])/den);vn=vf+h*direction*lam;qn=q+h*vn;return qn,vn,a+direction*lam,lam
# Independent scalar analytic implicit normal compliance: no penetration clipping and no adhesive force.
controls=[]
for y,v0 in [(.0001,-.02),(-1e-7,0.),(.0001,.02)]:
 M=np.eye(6)*2;v=np.zeros(6);v[4]=v0;q=np.zeros(6);q[4]=pa['ankle']+y;a=np.zeros(6);a[4]=-9.81;qn,vn,an,L=penalty_implicit(M,a,v,q,.001);gap_new=qn[4]-pa['ankle'];law=max(0.,-1e8*gap_new-25000*vn[4]);controls.append(dict(gap_before=y,v_before=v0,gap_after=float(gap_new),v_after=float(vn[4]),normal_force_N=L,law_residual_N=abs(L-law),pass_=bool(abs(L-law)<1e-8 and L>=0)))
def trial(steps):
 q=q_start.copy();v=v_start.copy();below=b1.copy();below[1]-=.002;up=b1.copy();up[1]+=.01;phases=[('settle',b1,below),('hold',below,below),('release',below,up)];rows=[];events=[];active=False;dt=.3/steps
 for name,s,e in phases:
  q0=np.r_[h1,s];q1=np.r_[h1,e];maxpen=0.;maxF=0.;active_count=0;maxres=0.;failure=None;sample=[]
  for n in range(steps):
   t=n*dt
   try:
    r,rv,ra=ref(t,.3,q0,q1);Mr,br,dr=dynamics(r,rv,A,6);M,b,dat=dynamics(q,v,A,6);tau=Mr@(ra+400*(r-q)+40*(rv-v))+br;af=np.linalg.solve(M,tau-b);qn,vn,a,lam=penalty_implicit(M,af,v,q,dt);gap=float(qn[4]-pa['ankle']);maxpen=max(maxpen,-gap);maxF=max(maxF,lam);forceLaw=max(0.,-1e8*gap-25000*vn[4]);maxres=max(maxres,abs(forceLaw-lam));F,N,st=net(dat,a);floorF=np.array([0,lam,0]);floorN=np.cross([q[3],0,q[5]],floorF);c=contact(P,F-floorF,N-floorN,setup);stn=childstate(qn[:3],[A,qn[3:]],p,pa);geo=[]
    for o in obs:
     lo,upv,pair,fb=Q4.exact_space(stn,o);floor=min(f[0][1] for f in stn['feet']);geo.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),floor_min_m=float(floor),clearance_m=lo,foot_collision=fb))
    if lam>0 and not active:events.append(dict(type='normal_activation',phase=name,time_s=t+dt,gap_m=gap,normal_N=lam,position_reset_m=0.));active=True
    if lam==0 and active:events.append(dict(type='normal_release',phase=name,time_s=t+dt,gap_m=gap,normal_N=lam,position_reset_m=0.));active=False
    active_count+=int(active)
    if c is None or not all(g['ok'] for g in geo) or maxres>1e-6:failure=dict(k=n,reason='STANCE' if c is None else 'GEOMETRY_OR_LAW',geometry=geo,gap_m=gap,force_N=lam);break
    if n in [0,steps//2,steps-1] or (events and events[-1]['phase']==name and events[-1]['time_s']==t+dt):sample.append(dict(k=n,gap_m=gap,v_normal_m_s=float(vn[4]),normal_N=lam,law_residual_N=abs(lam-forceLaw),total_force_N=F.tolist(),total_moment_Nm=N.tolist(),floor_force_N=floorF.tolist(),floor_moment_Nm=floorN.tolist(),stance_points=P.tolist(),stance_forces_N=c[0].tolist(),geometry=geo))
    q,v=qn,vn
   except (TypeError,ValueError,AssertionError,np.linalg.LinAlgError) as e:failure=dict(k=n,reason='IK_OR_DYNAMICS',detail=type(e).__name__);break
  rows.append(dict(name=name,completed=failure is None,first_fail=failure,max_penetration_m=maxpen,max_normal_N=maxF,active_samples=active_count,max_law_residual_N=maxres,samples=sample))
  if failure:break
 return dict(steps=steps,completed=len(rows)==3 and all(x['completed'] for x in rows),events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist())
result=[]
for n in [120,240]:
 r=trial(n);result.append(r);print(n,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'R10-COMPLIANT.json').write_text(json.dumps(dict(scope='finite compliance semi-implicit on normal spring/damper, no clipping, stiffness trial 1e8 N/m and damping 25000 N s/m, new extension only',baseline=base_result,controls=controls,results=result),indent=2,default=lambda x:x.item())+'\n')
