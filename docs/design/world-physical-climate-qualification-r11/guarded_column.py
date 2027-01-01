"""Finite-domain qualification of R11. Reject rather than clip unsupported mean diameters.
Separate candidate time step. Same microphysics, exact conservative transport.
Guard is research domain (not established universal maximum hydrometeor size).
Retain failure state, time, mass and number instead of letting tail velocities stall.
"""
import numpy as np,json
from particle_column import fixture,init,diam,step,temp,G,CPL,CPI,IOFF,speeds,F
from sorting_column import velocity
LIMIT=np.array([np.inf,.001,.015,.01,.02])
def calc(case,n,dtcap,scale=1.,disabled=False,method='mono'):
 f=fixture(n,case);w=f['w'].copy();N=init(f,scale);H=f['H'].copy();md,z,dz=f['md'],f['z'],f['dz']
 w0=w.sum();E0=(H+G*z*w.sum(0)).sum();ground=np.zeros(5);groundN=np.zeros(5);Eg=0.;t=0.;out=[];times=[];W=E=0.;L={x:0. for x in ['freeze','melt','self_events','self_to_precip','accretion','riming','cross_aggregate']};nextout=60.;maxD=0.;maxV=0.;steps=0;min_dt=1e99;max_dt=0.;failed=None
 def save():
  out.append(np.vstack((w/md,N/dz,temp(md,w,H)[None,:])));times.append(t)
 def check():
  D=diam(w,N);bad=(D>LIMIT[:,None])&(w>0);missing=(w[1:]>0)&(N[1:]<=0)
  if np.any(bad) or np.any(missing):
   return dict(time_s=t,unsupported_mass=float(w[bad].sum()),unsupported_cells=int(bad.sum()),max_diameter_m=float(D.max()),missing_number_mass=float(w[1:][missing].sum()),max_cell_water=float(w[bad].max()) if bad.any() else None)
  return None
 def vel():
  if method=='mono':
   v=speeds(diam(w,N),f['rho']);return v,v
  return velocity(w,N,f['rho'],method=='separate')
 save()
 while t<1800-1e-9:
  failed=check()
  if failed:break
  vm,vn=vel();dt=min(dtcap,.25*dz/max(.01,vm.max(),vn.max()),1800-t,nextout-t)
  if dt<1e-7:
   failed=dict(time_s=t,reason='dt underflow');break
  step(w,N,H,f,dt,L,scale,disabled)
  failed=check()
  if failed:
   failed['stage']='after microphysics, before sedimentation';break
  rem=dt
  while rem>1e-10:
   T=temp(md,w,H);vm,vn=vel();ds=min(rem,.35*dz/max(.01,vm.max(),vn.max()))
   for j in [1,2,3,4]:
    a=w[j]*vm[j]*ds/dz;b=N[j]*vn[j]*ds/dz;en=((CPL if j<3 else CPI)*T+(0 if j<3 else IOFF))*a
    w[j]-=a;N[j]-=b;H-=en
    w[j,:-1]+=a[1:];N[j,:-1]+=b[1:];H[:-1]+=en[1:]+G*dz*a[1:]
    ground[j]+=a[0];groundN[j]+=b[0];Eg+=en[0]+G*z[0]*a[0]
   rem-=ds
   failed=check()
   if failed:
    failed['stage']='during sedimentation';break
  W=max(W,abs(w.sum()+ground.sum()-w0)/w0);E=max(E,abs((H+G*z*w.sum(0)).sum()+Eg-E0)/abs(E0))
  maxD=max(maxD,float(diam(w,N).max()));maxV=max(maxV,float(vm.max()))
  assert np.isfinite(w).all() and np.isfinite(N).all() and w.min()>=0 and N.min()>=0
  t+=dt;steps+=1;min_dt=min(min_dt,dt);max_dt=max(max_dt,dt)
  if failed:break
  if t>=nextout-1e-9:save();nextout+=60
 if failed:save()
 return dict(case=case,n=n,dtcap=dtcap,scale=scale,disabled=disabled,method=method,completed=failed is None,time_s=t,failure=failed,ground=ground.tolist(),ground_total=float(ground.sum()),ground_number=groundN.tolist(),water_relative=float(W),energy_relative=float(E),max_diameter_m=maxD,max_velocity_m_s=maxV,steps=steps,dt_range=[min_dt if steps else None,max_dt if steps else None],ledger={k:float(v) for k,v in L.items()}),np.array(out),np.array(times)
if __name__=='__main__':
 rows=[];arr={}
 cases=[(c,n,dt,1.,False,'mono') for c in F['cases'] for n,dt in [(40,5),(80,5),(80,2.5),(160,2.5)]]
 cases +=[(c,80,2.5,s,off,'mono') for c in ['warm_cloud','mixed_seeded','cold_snow','warm_nose_snow'] for s,off in [(.1,False),(10,False),(1,True)]]
 cases +=[(c,80,2.5,1.,False,m) for c in ['mixed_seeded','cold_snow','warm_nose_snow','dry_snow'] for m in ['same','separate']]
 for j,(c,n,dt,s,off,m) in enumerate(cases):
  r,p,ts=calc(c,n,dt,s,off,m);key=f'case-{j:02}';r['key']=key;rows.append(r);arr[key+'-prof']=p;arr[key+'-time']=ts;print(r,flush=True)
  # Durable per-case checkpoints, even in a failed or interrupted run.
  json.dump(rows,open('guarded-results.json','w'),indent=2);np.savez_compressed('guarded-profiles.npz',**arr)
