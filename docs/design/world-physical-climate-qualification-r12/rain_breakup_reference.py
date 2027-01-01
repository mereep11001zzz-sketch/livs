"""Compare candidate Weber/equal fragment approximation to actual PySDM
Straub2010 stochastic breakup. Same initial mass and number, static rain box.
Different velocity/efficiency closure explicitly not a matched kernel test.
"""
import numpy as np,json
from PySDM import Formulae,Particulator
from PySDM.backends import CPU
from PySDM.environments import Box
from PySDM.dynamics import Collision,Coalescence
from PySDM.dynamics.collisions.breakup_fragmentations import Straub2010Nf
from PySDM.dynamics.collisions.coalescence_efficiencies import Straub2010Ec
from PySDM.dynamics.collisions.breakup_efficiencies import ConstEb
from sectional import setup,coag,deposit,group_mass
dt=2.;duration=600;vol=1000.;N0=np.array([200000,20000]);D0=np.array([.001,.003]);m0=1000*np.pi/6*D0**3
M0=np.dot(N0,m0);rows=[];arr={}
def summary(t,N,ms):
 return [t,float(N.sum()),float(np.dot(N,ms)),float(np.dot(N,ms**2)),float(np.dot(N[ms>1000*np.pi/6*.004**3],ms[ms>1000*np.pi/6*.004**3]))]
for B in [48,64,96]:
 for br in [False,True]:
  m,D,V=setup(B);N=np.zeros((2,1,B));ov=np.zeros((2,1,2))
  for nn,mm in zip(N0,m0):deposit(N[0,0],ov[0,0],float(nn),mm,m)
  L=np.zeros(13);T=np.array([280.]);md=np.array([1225.]);v=np.array([.003*1225.]);hh=[summary(0,N[0,0],m)];ns=[N[0,0].copy()]
  for t in range(1,int(duration/dt)+1):
   w=group_mass(N,m,ov,v);coag(N,ov,m,D,V,np.array([1.225]),T,md,w,dt,vol,0,L,br,False)
   if t*dt%60==0:hh.append(summary(t*dt,N[0,0],m));ns.append(N[0,0].copy())
  key=f'candidate-{B}-{br}';h=np.array(hh);arr[key+'-hist']=h;arr[key+'-N']=np.array(ns);arr[key+'-mass']=m
  row=dict(key=key,model='candidate',B=B,breakup=br,final_N=float(h[-1,1]),mass_error=float(np.max(abs(h[:,2]-M0)/M0)),overflow=float(ov[:,:,0].sum()),large_mass_fraction=float(h[-1,4]/h[-1,2]),break_events=float(L[3]));rows.append(row);print(row,flush=True)
for n in [1000,4000]:
 for seed in [17,53,91]:
  for br in [False,True]:
   formulae=Formulae(seed=seed,fragmentation_function='Straub2010Nf',collision_kernel='Geometric',constants={'KERNEL_GEOMETRIC_collection_efficiency':.5})
   env=Box(dt=dt,dv=vol,backend=CPU(formulae));env['rhod']=1.225
   dyn=Collision(coalescence_efficiency=Straub2010Ec(),breakup_efficiency=ConstEb(1.),fragmentation_function=Straub2010Nf(vmin=np.pi/6*.00001**3,nfmax=20),adaptive=False,warn_overflows=True) if br else Coalescence(adaptive=False)
   mult=np.r_[np.full(n//2,N0[0]//(n//2)),np.full(n//2,N0[1]//(n//2))].astype(np.int64)
   vv=np.repeat(m0/1000,n//2)
   part=Particulator(n_sd=n,environment=env,dynamics=(dyn,),attributes={'multiplicity':mult,'volume':vv})
   hh=[];snap=[]
   for t in range(0,601,60):
    part.advance(int(t/dt)-part.n_steps)
    nn=part.attributes['multiplicity'].to_ndarray().copy();mm=part.attributes['volume'].to_ndarray().copy()*1000
    hh.append(summary(t,nn,mm));snap.append(np.array([nn,mm]))
   key=f'pysdm-{n}-{seed}-{br}';h=np.array(hh);arr[key+'-hist']=h;arr[key+'-particles']=np.array(snap)
   row=dict(key=key,model='PySDM Straub2010',n_sd=n,seed=seed,breakup=br,final_N=float(h[-1,1]),mass_error=float(np.max(abs(h[:,2]-M0)/M0)),large_mass_fraction=float(h[-1,4]/h[-1,2]));rows.append(row);print(row,flush=True)
   json.dump(rows,open('rain-breakup-results.json','w'),indent=2);np.savez_compressed('rain-breakup-profiles.npz',**arr)
