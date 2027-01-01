"""Execute external PySDM 3.2.0 CPU, independently compare constant-kernel
coalescence and forced equal-three-fragment breakup against exact number ODE.
Same 1m³, 1e6 initial droplets each 1e-10 kg, K=1e-9 m³/s, 600 s.
Stochastic representation: seed/exact sample arrays retained.
"""
import numpy as np,json,warnings,time
from PySDM import Formulae,Particulator
from PySDM.backends import CPU
from PySDM.environments import Box
from PySDM.dynamics import Coalescence,Breakup
from PySDM.dynamics.collisions.breakup_fragmentations import AlwaysN
N0=1000000;m0=1e-10;K=1e-9;rho=1000.;dt=2.;rows=[];arr={}
for n in [250,1000,4000]:
 for seed in [17,53,91]:
  for frag in [False,True]:
   f=Formulae(seed=seed,collision_kernel='ConstantK',fragmentation_function='AlwaysN',constants={'KERNEL_CONSTANTK_a':K})
   dyn=Breakup(fragmentation_function=AlwaysN(3),adaptive=False,warn_overflows=True) if frag else Coalescence(adaptive=False)
   part=Particulator(n_sd=n,environment=Box(dv=1.,dt=dt,backend=CPU(f)),dynamics=(dyn,),attributes={'multiplicity':np.full(n,N0//n,dtype=np.int64),'volume':np.full(n,m0/rho)})
   hist=[];snaps=[]
   for t in range(0,601,60):
    part.advance(int(t/dt)-part.n_steps)
    N=part.attributes['multiplicity'].to_ndarray().copy();v=part.attributes['volume'].to_ndarray().copy()
    mk=v*rho;actualN=N.sum();actualM=np.dot(N,mk);expected=N0/(1+(.5 if not frag else -.5)*K*N0*t)
    if not np.isfinite(actualM):raise RuntimeError('invalid result')
    hist.append([t,actualN,expected,actualM,np.dot(N,mk**2)]);snaps.append(np.array([N,mk]))
   h=np.array(hist);key=f'{n}-{seed}-{frag}';arr[key+'-history']=h;arr[key+'-particles']=np.array(snaps)
   row=dict(n_sd=n,seed=seed,fragmentation=frag,max_N_rel=float(np.max(abs(h[:,1]-h[:,2])/h[:,2])),mass_rel=float(np.max(abs(h[:,3]-N0*m0)/(N0*m0))),final_N=float(h[-1,1]),reference_N=float(h[-1,2]))
   rows.append(row);print(row,flush=True);json.dump(rows,open('pysdm-results.json','w'),indent=2);np.savez_compressed('pysdm-profiles.npz',**arr)
