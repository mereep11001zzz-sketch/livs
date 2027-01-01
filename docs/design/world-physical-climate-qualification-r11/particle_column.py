"""R11 research: single representative diameter for each mass/number population.
Fixed column, R10 vapor kinetics retained to isolate number/collection changes.
No claim that monodisperse closures or constant efficiencies reproduce clouds.
Mass in kg/m², number in m⁻², diameter in m, time in physical world seconds.
"""
import numpy as np, math,json
from mixed_column import fixture,F,K,G,TR,CPI,CPL,IOFF,LF,ent,temp,cp,vapor_transfer
P=json.load(open('GATES-FROZEN.json'))['number_model']
rho=np.array([0.,1000.,1000.,917.,100.])
def diam(w,N):
 return np.cbrt(np.divide(6*w,np.pi*rho[:,None]*N,out=np.zeros_like(w),where=(rho[:,None]*N)>0))
def speeds(D,air):
 # Explicit spherical/Stokes candidate for cloud droplets, WSM6 rain/snow power laws; ice speed surrogate.
 out=np.zeros_like(D)
 out[1]=np.minimum(0.25,1000*G*D[1]**2/(18*1.8e-5))
 out[2]=841.9*D[2]**.8*np.sqrt(1.225/air)
 out[3]=np.minimum(1.0,200.*D[3]**.7)*np.sqrt(1.225/air)
 out[4]=11.72*D[4]**.41*np.sqrt(1.225/air)
 return out
def pair_kernel(d1,d2,v1,v2,E,spread=0):
 return np.pi/4*(d1+d2)**2*np.sqrt((v1-v2)**2+spread**2)*E
def exact_self(N,K,dt,volume):
 # N counts per m²; K m³/s; volume per m² = dz
 return N/(1+K*N*dt/(2*volume))
def init(f,scale=1.):
 w=f['w'];dz=f['dz'];N=np.zeros_like(w);T=f['T']
 N[1]=np.where(w[1]>1e-15,P['cloud_activation_per_m3']*dz*scale,0)
 N[3]=np.where(w[3]>1e-15,P['ice_seed_per_m3']*dz*scale,0)
 for j,n0,r in [(2,8e6,1000),(4,2e6*np.clip(np.exp(.12*(TR-T)),1,1e11/2e6),100)]:
  # WSM6 N0 exp(-lambda D), number integral N0/lambda, mass pi*r*N0/lambda^4
  N[j]=n0*(w[j]/dz/(np.pi*r*n0))**.25*dz*scale
 N[0]=0
 return N
def transfer(w,N,j,k,a,nt=None):
 if nt is None:nt=np.divide(a,w[j],out=np.zeros_like(a),where=w[j]>0)*N[j]
 w[j]-=a;w[k]+=a;N[j]-=nt;N[k]+=nt
def step(w,N,H,f,dt,L,scale,test_disable=False):
 md,p,dz=f['md'],f['p'],f['dz'];T=temp(md,w,H)
 for j,tau,new in [(1,K['liquid_relax_s'],True),(3,K['ice_relax_s'],False),(4,K['snow_relax_s'],False),(2,120.,False)]:
  old=w[j].copy();d=vapor_transfer(md,w,H,p,j,tau,dt,new)
  # Number is not changed by growth/evap unless population entirely vanishes.
  if j==1:
   mask=(old<=1e-15)&(w[j]>1e-15)&(N[j]<=0)
   N[j]=np.where(mask,P['cloud_activation_per_m3']*dz*scale,N[j])
  N[j]=np.where(w[j]>0,N[j],0)
 # Homogeneous freezing and warming melt, preserve number of converted population.
 T=temp(md,w,H);fr=(T<K['homogeneous_freeze_threshold_K'])*(-np.expm1(-dt/K['homogeneous_freeze_s']))
 for j,k in [(1,3),(2,4)]:
  a=w[j]*fr;transfer(w,N,j,k,a);L['freeze']+=a.sum()
 for j,k in [(3,1),(4,2)]:
  T=temp(md,w,H);avail=np.maximum(T-TR,0)*cp(md,w)/LF
  a=np.minimum(avail,w[j]*(-np.expm1(-dt*np.maximum(T-TR,0)/K['melt_s_K'])))
  transfer(w,N,j,k,a);L['melt']+=a.sum()
 if test_disable:return
 # Self-coalescence/aggregation: a declared within-class velocity spread; 
 # collision rate exact for frozen K, products cross the declared size threshold.
 for j,k,eff,cut in [(1,2,P['coalescence_efficiency'],P['rain_transfer_diameter_m']),(3,4,P['aggregation_efficiency'],P['snow_transfer_diameter_m']),(2,2,.5,0),(4,4,.3,0)]:
  D=diam(w,N);V=speeds(D,f['rho']);kernel=pair_kernel(D[j],D[j],V[j],V[j],eff,P['dispersion_fraction']*V[j])
  # product diameter accounts for density change if phase category changes
  prod=D[j]*(2*rho[j]/rho[k])**(1/3)
  migrate=(prod>=cut)&(j!=k)
  events=N[j]-exact_self(N[j],kernel,dt,dz)
  events=np.where(migrate,np.minimum(events,.5*N[j]),events)
  a=np.where(migrate,np.divide(2*events*w[j],N[j],out=np.zeros_like(events),where=N[j]>0),0)
  w[j]-=a;w[k]+=a
  N[j]-=events*np.where(migrate,2.,1.)
  if j!=k:N[k]+=np.where(migrate,events,0)
  L['self_events']+=events.sum();L['self_to_precip']+=a.sum()
 # Accretion: one donor removed, collector number stays same; frozen kernels over step.
 # Ice+cloud liquid and snow+cloud liquid at T<TR (riming), plus ice-snow aggregation.
 for j,k,eff,only_cold,label in [(1,2,.5,False,'accretion'),(1,3,P['riming_efficiency'],True,'riming'),(1,4,P['riming_efficiency'],True,'riming'),(3,4,P['aggregation_efficiency'],False,'cross_aggregate')]:
  D=diam(w,N);V=speeds(D,f['rho']);T=temp(md,w,H)
  kernel=pair_kernel(D[j],D[k],V[j],V[k],eff)
  frac=-np.expm1(-kernel*N[k]*dt/dz)
  if only_cold:
   frac*=T<TR
   # limit liquid->solid growth to remaining sensible cold enthalpy
   a=np.minimum(w[j]*frac,np.maximum(TR-T,0)*cp(md,w)/LF)
   frac=np.divide(a,w[j],out=np.zeros_like(a),where=w[j]>0)
  a=w[j]*frac;removed=N[j]*frac
  w[j]-=a;w[k]+=a;N[j]-=removed;L[label]+=a.sum()
 # Exact empty-mass removal, no floor adding water or number.
 N[:]=np.where(w>0,N,0);N[0]=0
def simulate(case,n,dtcap,scale=1.,disabled=False):
 f=fixture(n,case);w=f['w'].copy();N=init(f,scale);H=f['H'].copy();md,z,dz=f['md'],f['z'],f['dz']
 w0=w.sum();E0=(H+G*z*w.sum(0)).sum();ground=np.zeros(5);groundN=np.zeros(5);Eg=0.;t=0.;nextout=60.;records=[];hist=[];maxW=maxE=0.;L={x:0. for x in ['freeze','melt','self_events','self_to_precip','accretion','riming','cross_aggregate']}
 def save():
  records.append(np.vstack((w/md,N/dz,temp(md,w,H)[None,:])));hist.append([t,*ground,*groundN])
 save()
 while t<1800-1e-9:
  vel=speeds(diam(w,N),f['rho']);dt=min(dtcap,.30*dz/max(15.,vel.max()*1.5),1800-t,nextout-t)
  step(w,N,H,f,dt,L,scale,disabled)
  vel=speeds(diam(w,N),f['rho'])
  # Split conservative sedimentation if microphysics produced faster particles.
  sub=max(1,int(np.ceil(vel.max()*dt/dz/.4)))
  for _ in range(sub):
   T=temp(md,w,H);vel=speeds(diam(w,N),f['rho'])
   for j in [1,2,3,4]:
    frac=np.minimum(.4,vel[j]*dt/sub/dz)
    a=w[j]*frac;b=N[j]*frac;energy=((CPL if j<3 else CPI)*T+(0 if j<3 else IOFF))*a
    w[j]-=a;N[j]-=b;H-=energy
    w[j,:-1]+=a[1:];N[j,:-1]+=b[1:];H[:-1]+=energy[1:]+G*dz*a[1:]
    ground[j]+=a[0];groundN[j]+=b[0];Eg+=energy[0]+G*z[0]*a[0]
  t+=dt
  maxW=max(maxW,abs(w.sum()+ground.sum()-w0)/w0);maxE=max(maxE,abs((H+G*z*w.sum(0)).sum()+Eg-E0)/abs(E0))
  if not np.isfinite(w).all() or not np.isfinite(N).all() or w.min()<-1e-12 or N.min()<-1e-8:raise RuntimeError((case,n,t,w.min(),N.min()))
  if t>=nextout-1e-9:save();nextout+=60
 return dict(case=case,n=n,dtcap=dtcap,scale=scale,disabled=disabled,ground=ground.tolist(),ground_total=float(ground.sum()),ground_number=groundN.tolist(),water_relative=float(maxW),energy_relative=float(maxE),ledger={k:float(v) for k,v in L.items()},final_N=N.sum(axis=1).tolist(),final_water=w.sum(axis=1).tolist()),np.array(records),np.array(hist)
if __name__=='__main__':
 rows=[];arr={}
 for case in F['cases']:
  for n,dt in [(40,5),(80,5),(80,2.5),(160,2.5)]:
   row,pr,hi=simulate(case,n,dt);key=f'{case}-{n}-{dt}';arr[key+'-prof']=pr;arr[key+'-hist']=hi;rows.append(row);print(key,row['ground_total'],row['ledger'],flush=True)
 for case in ['warm_cloud','mixed_seeded','cold_snow','warm_nose_snow']:
  for scale,off in [(.1,False),(10,False),(1,True)]:
   row,pr,hi=simulate(case,80,2.5,scale,off);key=f'{case}-{scale}-{off}';arr[key+'-prof']=pr;arr[key+'-hist']=hi;rows.append(row);print(key,row['ground_total'],flush=True)
 np.savez_compressed('particle-profiles.npz',**arr);json.dump(rows,open('particle-results.json','w'),indent=2)
