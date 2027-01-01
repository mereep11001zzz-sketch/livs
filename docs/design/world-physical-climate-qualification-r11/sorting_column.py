"""R11 side-by-side gamma/exponential fall moment closure, same microphysics.
Only sedimentation differs from shared candidate; R/S mass and number velocity
computed independently or forced same (matched negative). Ice/cloud remain mono.
"""
import numpy as np,json,math
from particle_column import fixture,init,diam,speeds,step,temp,G,CPL,CPI,IOFF
def velocity(w,N,air,sorting):
 D=diam(w,N);vm=speeds(D,air);vn=vm.copy()
 for j,a,b in [(2,841.9,.8),(4,11.72,.41)]:
  L=D[j]/6**(1/3)
  vm[j]=a*L**b*math.gamma(4+b)/6*np.sqrt(1.225/air)
  vn[j]=a*L**b*math.gamma(1+b)*np.sqrt(1.225/air) if sorting else vm[j]
 return vm,vn
def sim(case,sorting,n=80,dtcap=2.5):
 f=fixture(n,case);w=f['w'].copy();N=init(f);H=f['H'].copy();md,z,dz=f['md'],f['z'],f['dz']
 w0=w.sum();E0=(H+G*z*w.sum(0)).sum();ground=np.zeros(5);groundN=np.zeros(5);Eg=0.;t=0.;out=[];W=E=0.;L={x:0. for x in ['freeze','melt','self_events','self_to_precip','accretion','riming','cross_aggregate']};nextout=60.;maxD=0.;maxV=0.
 def save():out.append(np.vstack((w/md,N/dz,temp(md,w,H)[None,:])))
 save()
 while t<1800-1e-9:
  vm,vn=velocity(w,N,f['rho'],sorting);dt=min(dtcap,.25*dz/max(.01,vm.max(),vn.max()),1800-t,nextout-t)
  step(w,N,H,f,dt,L,1.)
  # adaptive substeps for sedimentation following microphysics (no velocity clipping)
  rem=dt
  while rem>1e-10:
   T=temp(md,w,H);vm,vn=velocity(w,N,f['rho'],sorting);ds=min(rem,.35*dz/max(.01,vm.max(),vn.max()))
   for j in [1,2,3,4]:
    a=w[j]*vm[j]*ds/dz;b=N[j]*vn[j]*ds/dz;en=((CPL if j<3 else CPI)*T+(0 if j<3 else IOFF))*a
    w[j]-=a;N[j]-=b;H-=en
    w[j,:-1]+=a[1:];N[j,:-1]+=b[1:];H[:-1]+=en[1:]+G*dz*a[1:]
    ground[j]+=a[0];groundN[j]+=b[0];Eg+=en[0]+G*z[0]*a[0]
   rem-=ds
  t+=dt
  W=max(W,abs(w.sum()+ground.sum()-w0)/w0);E=max(E,abs((H+G*z*w.sum(0)).sum()+Eg-E0)/abs(E0))
  maxD=max(maxD,float(diam(w,N).max()));maxV=max(maxV,float(vm.max()))
  assert np.isfinite(w).all() and np.isfinite(N).all() and w.min()>=0 and N.min()>=0
  if t>=nextout-1e-9:save();nextout+=60
 return dict(case=case,sorting=sorting,ground=ground.tolist(),ground_total=float(ground.sum()),ground_number=groundN.tolist(),water_relative=W,energy_relative=E,max_diameter_m=maxD,max_velocity_m_s=maxV,ledger={k:float(v) for k,v in L.items()}),np.array(out)
if __name__=='__main__':
 rows=[];arr={}
 for c in ['mixed_seeded','cold_snow','warm_nose_snow','dry_snow']:
  for sort in [False,True]:
   r,p=sim(c,sort);rows.append(r);arr[c+'-'+str(sort)]=p;print(r,flush=True)
 json.dump(rows,open('sorting-column-results.json','w'),indent=2);np.savez_compressed('sorting-column-profiles.npz',**arr)
